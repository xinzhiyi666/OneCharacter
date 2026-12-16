#include "CoreMinimal.h"
#include "Interfaces/IPluginManager.h"
#include "Modules/ModuleManager.h"
#include "DNAAsset.h"
#include "DNAUtils.h"
#include "MetaHumanCharacterIdentity.h"
#include "MetaHumanRigEvaluatedState.h"

class FRigProbe : public IModuleInterface
{
public:
    virtual void StartupModule() override
    {
        FString Output;
        if (!FParse::Value(FCommandLine::Get(), TEXT("OCExportDNA="), Output))
        {
            return;
        }

        const FString Content = FPaths::ConvertRelativePathToFull(
            IPluginManager::Get().FindPlugin(TEXT("MetaHumanCharacter"))->GetContentDir());
        const FString Face = Content / TEXT("Face/IdentityTemplate");
        UDNAAsset* Asset = GetDNAAssetFromFile(Face / TEXT("SKM_Face.dna"), GetTransientPackage());
        FMetaHumanCharacterIdentity Identity;
        if (!Asset || !Identity.Init(Face, Content / TEXT("Body/IdentityTemplate"), Asset,
                                    EMetaHumanCharacterOrientation::Y_UP))
        {
            UE_LOG(LogTemp, Error, TEXT("OC: Could not initialize the MetaHuman face model"));
            return;
        }
        auto State = Identity.CreateState();
        if (!State)
        {
            UE_LOG(LogTemp, Error, TEXT("OC: Cannot create a neutral face state"));
            return;
        }
        if (State->EvaluateGizmos(State->Evaluate().Vertices).Num() != 22)
        {
            UE_LOG(LogTemp, Error, TEXT("OC: Unexpected 5.6 face gizmo layout"));
            return;
        }

        // One shared neutral for both actors. UE gizmos use centimetres, Z up.
        // Taper the jaw and soften the bridge before fitting the two busts.
        auto Offset = [&State](int32 Index, FVector3f Delta)
        {
            FVector3f Position;
            State->GetGizmoPosition(Index, Position);
            State->SetGizmoPosition(Index, Position + Delta, true, true);
        };
        Offset(14, FVector3f(-0.24f, 0.0f, 0.06f));
        Offset(17, FVector3f(0.0f, -0.10f, 0.13f));
        Offset(13, FVector3f(0.0f, -0.18f, -0.05f));
        const auto Character = State->StateToDna(Asset);
        WriteDNAToFile(&Character.Get(), EDNADataLayer::All, Output);
        UE_LOG(LogTemp, Display, TEXT("OC: Exported new face to %s"), *Output);
    }
};

IMPLEMENT_MODULE(FRigProbe, RigProbe)
