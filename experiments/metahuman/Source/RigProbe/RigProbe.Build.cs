using UnrealBuildTool;
using System.IO;

public class RigProbe : ModuleRules
{
    public RigProbe(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "Projects", "RigLogicModule"
        });
        // The 5.6 Launcher build ships this editor module as a binary. Link its
        // public API without asking UBT to rebuild the installed plugin.
        string plugin = Path.Combine(EngineDirectory, "Plugins/MetaHuman/MetaHumanCoreTechLib");
        string intermediates = Path.Combine(plugin, "Intermediate/Build/Win64");
        PrivateIncludePaths.Add(Path.Combine(plugin, "Source/MetaHumanCoreTechLib/Public"));
        PrivateIncludePaths.Add(Path.Combine(intermediates, "UnrealEditor/Inc/MetaHumanCoreTechLib/UHT"));
        PrivateDefinitions.Add("METAHUMANCORETECHLIB_API=DLLIMPORT");
        PublicAdditionalLibraries.Add(Path.Combine(intermediates,
            "x64/UnrealEditor/Development/MetaHumanCoreTechLib/UnrealEditor-MetaHumanCoreTechLib.lib"));
    }
}
