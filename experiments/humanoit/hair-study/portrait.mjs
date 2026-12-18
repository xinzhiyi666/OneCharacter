// Local research only. Use the pinned editor's installer and portrait service.
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {mkdir, readFile, writeFile} from 'node:fs/promises'
import {dirname, join, resolve} from 'node:path'
import {setTimeout as pause} from 'node:timers/promises'
import {fileURLToPath, pathToFileURL} from 'node:url'
import {parseArgs} from 'node:util'

const script = fileURLToPath(import.meta.url)
const root = resolve(dirname(script), '../../..')
const home = join(root, 'local/humanoit')
const editor = join(home, 'upstream')
const models = join(home, 'safe-hair')
const study = join(home, 'hair-study')
const sha = b => createHash('sha256').update(b).digest('hex')
const {values} = parseArgs({options:{'accept-safe-hair-terms':{type:'boolean'}, actor:{type:'string'}}})
const actors = ['heartwing', 'skye']
if (!values['accept-safe-hair-terms']) throw Error('Review the portrait hair terms in experiments/humanoit/README.md')
if (values.actor && !actors.includes(values.actor)) throw Error('Unknown character')
if (execFileSync('git', ['rev-parse', 'HEAD'], {cwd:editor, encoding:'utf8'}).trim() !==
    '577032eaa47d7a0e7d3e17f314a07f1b88553ba8') throw Error('Use the pinned Humanoit revision')
const upstream = name => import(pathToFileURL(join(editor, 'services', name + '.mjs')).href)
const {hairSetup} = await upstream('safe-hair-setup')
const {hairPackage} = await upstream('safe-hair-package')
const {safeHairService} = await upstream('safe-hair')
const setup = hairSetup({external:null, home:models})
let current = setup.start({accepted:true, revision:hairPackage.revision})
let last
while (current.state === 'installing') {
  if (last !== current.message) console.log(current.message)
  last = current.message
  await pause(3000)
  current = setup.status()
}
if (current.state !== 'ready') throw Error(current.message)
await setup.prepare()
await mkdir(study, {recursive:true})
const service = safeHairService(models)
try {
  for (const actor of actors) {
    if (values.actor && values.actor !== actor) continue
    const png = await readFile(join(root, 'inputs', actor, 'intermediate/rodin/3d-modeling/neutral',
      actor + '-v02-neutral-source.png'))
    const {task} = await service.start({image:'data:image/png;base64,' + png.toString('base64')})
    let bytes
    do {
      await pause(1500)
      bytes = await service.poll({task, pigment:1})
      if (!Buffer.isBuffer(bytes) && last !== bytes.message) {
        console.log(actor, bytes.message)
        last = bytes.message
      }
    } while (!Buffer.isBuffer(bytes))
    const dest = join(study, actor + '-portrait')
    const receipt = {source:sha(png), recipe:sha(await readFile(script)), portrait:sha(bytes),
      package:hairPackage.revision, backend:current.backend, edge:bytes.edge}
    await writeFile(dest+'.bin', bytes)
    await writeFile(dest+'.json', JSON.stringify(receipt, null, 2)+'\n')
    console.log(actor, current.backend, 'Verified portrait', bytes.length)
  }
} finally {
  service.close()
}
