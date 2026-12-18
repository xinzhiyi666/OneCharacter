// Run Humanoit's unmodified editor and package service locally. No character inputs go to a remote service.
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {readFile, readdir, writeFile} from 'node:fs/promises'
import {basename, dirname, join, resolve} from 'node:path'
import {fileURLToPath, pathToFileURL} from 'node:url'
import {parseArgs} from 'node:util'

const revision = '577032eaa47d7a0e7d3e17f314a07f1b88553ba8'
const script = fileURLToPath(import.meta.url)
const root = resolve(dirname(script), '../..')
const home = join(root, 'local/humanoit')
const editor = join(home, 'upstream')
const {values, positionals} = parseArgs({allowPositionals:true, options:{
  'accept-epic-terms':{type:'boolean'}, 'accept-safe-hair-terms':{type:'boolean'}, actor:{type:'string'}, route:{type:'string'},
}})
const actors = ['heartwing','skye']
const routes = ['2d','3d']
if (positionals.length && (positionals.length !== 1 || positionals[0] !== 'setup'))
  throw Error('Expected setup or no positional arguments')
for (const [option, allowed] of [['actor',actors], ['route',routes]])
  if (values[option] !== undefined && !allowed.includes(values[option]))
    throw Error('Unknown --' + option + '. Expected one of: ' + allowed)
if (!values['accept-epic-terms']) {
  throw Error('Review the editor and export licenses first. See experiments/humanoit/README.md.')
}
if (execFileSync('git', ['rev-parse', 'HEAD'], {cwd:editor, encoding:'utf8'}).trim() !== revision)
  throw Error('Use the tested Humanoit checkout at ' + revision)
process.chdir(editor)
process.env.HUMANOIT_PACKAGES_ROOT = join(home, 'packages')
process.env.HUMANOIT_EPIC_ROOT = join(home, 'epic')
const upstream = name => import(pathToFileURL(join(editor, name)).href)
const sha = b => createHash('sha256').update(b).digest('hex')

async function setup() {
  const {installCharacter, inspectCharacter} = await upstream('services/character-install.mjs')
  const {modelRoot:root, epicRoot:pack} = await upstream('services/epic-paths.mjs')
  const {models} = await upstream('services/package-catalog.mjs')
  const {downloadVerified} = await upstream('services/package-download.mjs')
  const {readModel} = await upstream('services/package-store.mjs')
  const signal = new AbortController().signal
  for (const id of ['body', 'head', 'rig', 'dna', 'maps'])
    await installCharacter(id, {root, pack, signal, progress:({message}) => { if (message) console.log(message) }})
  try { await readModel('face', root) }
  catch { await downloadVerified(join(root, models.face.path), models.face, () => {}, signal) }
  console.log(await inspectCharacter(pack, root, signal))
}

async function solve(scan) {
  const ctx = window.forma
  const {autoAlign} = await import('/src/app/auto-align/index.js')
  const {solveAppearance} = await import('/src/app/appearance/solve.js')
  const {facePlacement, slot} = await import('/src/app/reference-data.js')
  const {saveAsset} = await import('/src/app/storage.js')
  const {detect} = await import('/src/app/auto-align/detect.js')
  const image = new Image()
  image.src = '/oc/ref.png'
  await image.decode()
  const details = {}
  ctx.motion.stop()
  if (ctx.s.preset !== 'neutral' || ctx.s.engine !== 'epic') throw Error('Expected an unmodified neutral project')
  if (scan) {
    const {parseScan} = await import('/src/conform/scan.js')
    const {buildTarget, extent, registrationDefaults} = await import('/src/conform/custom-target.js')
    const {fitCustom, releaseCustomFit} = await import('/src/conform/custom/index.js')
    const {commitConform} = await import('/src/conform/apply.js')
    const mesh = await parseScan(new Uint8Array(await (await fetch('/oc/model.glb')).arrayBuffer()))
    const b = ctx.runtime.root
    const target = buildTarget(b, mesh, null, {...registrationDefaults(), variant:'head', height:35})
    const {positionsCm, triangles} = target
    const floor = extent(positionsCm).lo[1]
    const {points, retry, error} = await detect(image, true)
    if (error || retry) throw Error(error || 'Verify handedness on this scan')
    // Same landmarks as the editor front-view fit. Cast orthographic rays from
    // the donor camera, in cm (35 cm frame, scan bottom 19 cm below center).
    const {Ray, Vector3} = await import('/node_modules/three/build/three.module.js')
    const vertices = [new Vector3(), new Vector3(), new Vector3()]
    const hit = new Vector3()
    const keypoints = []
    function pin(index, id) {
      const {x, y} = points[id]
      const ray = new Ray(new Vector3(35 * x, floor + 19 + 35 * y, 100), new Vector3(0, 0, -1))
      let position
      for (let t = 0; t < triangles.length; t += 3) {
        for (let k = 0; k < 3; k++) vertices[k].fromArray(positionsCm, 3 * triangles[t+k])
        if (ray.intersectTriangle(...vertices, false, hit) && (!position || hit.z > position[2]))
          position = hit.toArray()
      }
      if (!position) throw Error('Missing scan intersection for ' + id)
      keypoints.push({index, position})
    }
    for (const [idx, l, r] of [[3896,263,33], [4009,362,133], [4050,386,159], [7636,374,145],
      [11424,358,129], [6135,291,61]]) {
      pin(idx, l)
      pin(b.head.mirrorVertex(idx), r)
    }
    for (const [idx, id] of [[2935,6], [17088,1], [17148,2], [2909,0], [2879,17], [16958,175], [2977,152]])
      pin(idx, id)
    // The GLB is a bust, not a bare head scan. The surface solver would
    // otherwise fit the skull to hair, ears to side locks and neck to clothing.
    // Use the frontal oval below a small brow allowance, on the near side only.
    const oval = [10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,
      152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
    const width = points[454].x - points[234].x
    const top = Math.max(...[70,105,107,336,334,300].map(i => points[i].y)) + .06 * width
    const cutZ = keypoints.find(p => p.index === 17088).position[2] - 35 * width * .43
    const inside = new Uint8Array(positionsCm.length / 3)
    for (let i = 0; i < inside.length; i++) {
      const x = positionsCm[3*i] / 35, y = (positionsCm[3*i+1] - floor - 19) / 35
      if (y > top || positionsCm[3*i+2] < cutZ) continue
      for (let k = 0, j = oval.length - 1; k < oval.length; j = k++) {
        const a = points[oval[k]], b = points[oval[j]]
        if ((a.y > y) !== (b.y > y) && x < a.x + (b.x-a.x)*(y-a.y)/(b.y-a.y)) inside[i] ^= 1
      }
    }
    const faces = []
    for (let i = 0; i < triangles.length; i += 3) {
      const a = triangles[i], b = triangles[i+1], c = triangles[i+2]
      if (inside[a] && inside[b] && inside[c]) faces.push(a,b,c)
    }
    details.triangles = {input:triangles.length / 3, face:faces.length / 3}
    console.log('Solving the neutral scan, pins:', keypoints.length, 'faces:', faces.length / 3)
    // Follow the editor's Head / Auto solve. The cropped face has no valid
    // neck or body; the optional vertex projection would fit the open edges.
    const result = await fitCustom(b, positionsCm, new Uint32Array(faces), {
      variant:'head', keypoints, fitFace:true, autoSolve:true, align:true, aligned:false,
      settings:{iterations:0, applyNeckSeamSmoothing:false}, refine:false,
    })
    await releaseCustomFit(b)
    if (result.diagnostics.refined || !result.diagnostics.autoSolve || !result.face)
      throw Error('Expected the native automatic head solve without vertex projection')
    details.scan = {...result.face.diagnostics, autoSolve:true, refined:false}
    await commitConform(ctx, {head:{customFace:result.face}}, {isolate:true}, console.log)
  }
  const key = slot('Front', true)
  const file = await (await fetch(image.src)).arrayBuffer()
  const asset = await saveAsset(file, 'neutral.png', {bytes:file.byteLength})
  ctx.s.attachments[key] = {...asset, ...facePlacement(), name:'neutral.png'}
  const pair = {key, angle:'Front', item:() => ctx.s.attachments[key], layer:document.createElement('div')}
  pair.layer.append(image)
  // The scan supplies the shape in 3D. Register the scan photo only for appearance.
  const fit = await autoAlign(ctx, [pair], true, scan ? 'photo' : 'face')
  if (!fit || (!scan && !fit.results[0]?.changed)) throw Error('No reference fit')
  details.registration = fit
  console.log('Registration:', JSON.stringify(details))
  const look = await solveAppearance(ctx, pair, 'all')
  if (!look?.layers) throw Error('No appearance solve')
  details.layers = Object.fromEntries(Object.entries(look.layers).map(([name, r]) => [name, r.changed]))
  console.log('Appearance:', JSON.stringify(details.layers))
  return details
}

async function groom({scan, edge}) {
  const ctx = window.forma
  const studio = ctx.stage.figure.studio
  const {settings} = await import('/src/hair-studio/curves.js')
  const {encodeAsset, fitDefaults, readWig, fittedGeometry, solve, finishSolve} =
    await import('/src/hair-studio/import.js')
  const {saveAsset} = await import('/src/app/storage.js')
  const {applyStyle} = await import('/src/hair-studio/library.js')
  const raw = await (await fetch('/oc/hair')).arrayBuffer()
  let data, style, color, mesh
  // Follow Hair Studio's Import and Portrait paths, without guide/colour edits.
  if (scan) {
    const wig = await readWig(new File([raw], 'wig.glb', {type:'model/gltf-binary'}))
    if (!wig.flowMap || wig.indices.length > 600000)
      throw Error('Native hair placement and texture flow require a textured mesh within the index limit')
    mesh = {automaticPlacement:!!wig.fit, triangles:wig.indices.length/3,
      flow:[wig.flowMap.width, wig.flowMap.height]}
    console.log('Native wig options:', JSON.stringify(mesh))
    const fit = {...fitDefaults, ...wig.fit}
    if (wig.up) fit.up = wig.up
    console.log('Mesh placement:', JSON.stringify(fit))
    const geometry = fittedGeometry(wig, fit)
    const curves = await solve(geometry, fit, () => {}, new AbortController().signal,
        wig.flowMap, wig.flowMap?.coverage ? studio.scalpRadius : null)
    geometry.dispose()
    style = finishSolve({...settings('custom'), pending:true, fit}, curves)
    data = {positions:wig.positions, indices:wig.indices, flowMap:wig.flowMap, ...curves}
    color = wig.color ?? ctx.s.look.hairColor
  } else {
    const {rootHold} = await import('/src/hair-studio/flow.js')
    const {cutBounds} = await import('/src/hair-studio/trim.js')
    const {fitSafeHair} = await import('/src/hair-studio/safe-hair.js')
    const fitted = fitSafeHair(raw, studio.scalpRadius)
    data = fitted.data
    color = fitted.color
    style = {...settings('custom'), fit:{...fitDefaults, follow:false}, strandOnly:true, pending:false,
      density:20000, clump:0, frizz:0, hold:rootHold(data.fibers), renderMode:'strands', width:120}
    if (Number.isFinite(edge)) {
      const {min,max} = cutBounds(data)
      const height = Math.round(edge * fitted.mapping.scaleY + fitted.mapping.originY)
      if (height > min && height <= max) style.edgeHeight = height
    }
  }
  const name = scan ? 'Imported mesh' : 'Portrait hairstyle'
  const item = await saveAsset(encodeAsset(data), name)
  await applyStyle(ctx, {groom:style, color, item, name})
  if (!ctx.stage.figure.studio?.root.visible || !data.links.length || style.edits.length)
    throw Error('Expected an unedited native groom with strands')
  console.log('Native hair:', name, data.links.length, color)
  return {kind:scan ? 'mesh' : 'safe-hair', color, strands:data.links.length, edits:style.edits.length,
    fit:style.fit, strandOnly:!!style.strandOnly, mesh}
}

async function run(browser, port, actor, dimension) {
  const scan = dimension === '3d'
  const name = actor + '-' + dimension
  const folder = join(root, 'inputs', actor, 'intermediate/rodin/3d-modeling/neutral')
  const sources = {'ref.png': scan ? join(root, 'benchmark/Media/images', actor, 'rodin/native/001_+0_+0.png')
    : join(folder, actor + '-v02-neutral-source.png')}
  if (scan) {
    const files = (await readdir(folder)).filter(f => f.endsWith('.glb'))
    if (files.length !== 1) throw Error('Expected one neutral scan')
    sources['model.glb'] = join(folder, files[0])
  }
  if (!scan && !values['accept-safe-hair-terms']) throw Error('Review the additional portrait hair terms first')
  const hair = join(home, 'hair-study', actor+(scan ? '-wig' : '-portrait'))
  sources.hair = hair + (scan ? '.glb' : '.bin')
  const receipt = JSON.parse(await readFile(hair + '.json','utf8'))
  if (receipt.source !== sha(await readFile(sources[scan ? 'model.glb' : 'ref.png']))
      || (scan ? receipt.wig : receipt.portrait) !== sha(await readFile(sources.hair)))
    throw Error('Hair receipt does not match the neutral input')
  const transform = join(dirname(script), 'hair-study', scan ? 'prepare_wig.py' : 'portrait.mjs')
  if (receipt.recipe !== sha(await readFile(transform))) throw Error('Stale hair preparation')
  const prefix = join(home, name)
  const url = 'http://127.0.0.1:' + port
  const page = await browser.newPage({viewport:{width:1200,height:840}})
  page.setDefaultTimeout(180000)
  page.on('pageerror', e => console.error(e.message))
  page.on('console', m => {
    if (['error','log'].includes(m.type())) console.log(name, m.text().slice(0,700))
  })
  await page.route('**/*', route => {
    const u = new URL(route.request().url())
    if (u.origin !== url) return route.abort()
    const path = sources[u.pathname.slice(4)]
    if (u.pathname.startsWith('/oc/') && path) return route.fulfill({path})
    return route.continue()
  })
  console.log('Opening', name)
  try {
    await page.goto(url+'/editor.html?qa=1&engine=epic&preset=neutral&dynamic=0&tab=Face&focus=head')
    await page.waitForFunction(() => window.forma && !forma.loading && document.documentElement.dataset.ready === 'true')
    const result = await page.evaluate(solve, scan)
    result.groom = await page.evaluate(groom, {scan, edge:receipt.edge})
    result.groom.recipe = receipt.recipe
    result.groom.input = sha(await readFile(sources.hair))
    await page.route('**/oc/export', async route => {
      const bytes = route.request().postDataBuffer()
      if (bytes.toString('ascii',0,4) !== 'glTF' || bytes.readUInt32LE(8) !== bytes.length) throw Error('Invalid GLB')
      const doc = JSON.parse(bytes.toString('utf8', 20, 20+bytes.readUInt32LE(12)))
      const channels = doc.meshes.find(m => m.extras?.targetNames?.includes('jawOpen'))?.extras.targetNames
      if (channels?.length !== 51 || !channels.includes('tongueOut')) throw Error('Unexpected game shape channels')
      const cards = doc.nodes.find(n => n.name === 'Baked hair cards')
      const part = doc.meshes[cards?.mesh]?.primitives[0]
      const material = doc.materials[part?.material]
      if (part?.attributes.COLOR_0 == null || material?.alphaMode !== 'BLEND'
          || !material.pbrMetallicRoughness.baseColorTexture) throw Error('Missing hair cards or color/opacity map')
      result.groom.vertices = doc.accessors[part.attributes.POSITION].count
      await writeFile(prefix+'.glb', bytes)
      result.sha256 = sha(bytes)
      await route.fulfill({status:200,body:'ok'})
    })
    const confirm = page.getByRole('button', {name:'I agree and download',exact:true})
    const exported = page.evaluate(async () => {
      const {exportAsset} = await import('/src/app/export.js')
      return exportAsset(forma, 'game', async bytes => (await fetch('/oc/export', {method:'POST',body:bytes})).ok)
    })
    await confirm.click()
    if (!scan) await confirm.click()
    if (!await exported || !result.sha256) throw Error('Missing local export')
    const inputs = {}
    for (const [key, f] of Object.entries(sources)) {
      if (key !== 'hair') inputs[basename(f)] = sha(await readFile(f))
    }
    const recipe = sha(await readFile(script))
    await writeFile(prefix+'.json', JSON.stringify({actor, dimension, revision, recipe, inputs, ...result}, null, 2)+'\n')
    console.log('Verified', name, result.sha256)
  } finally {
    await page.close()
  }
}

if (positionals[0] === 'setup') await setup()
else {
  const {createServer} = await upstream('node_modules/vite/dist/node/index.js')
  const {chromium} = await upstream('node_modules/playwright-core/index.mjs')
  const port = 5939
  const server = await createServer({mode:'backend', logLevel:'error', server:{host:'127.0.0.1', port, strictPort:true}})
  let browser
  try {
    await server.listen()
    browser = await chromium.launch({channel:'chrome', headless:true, args:['--enable-unsafe-swiftshader']})
    for (const actor of actors) for (const dimension of routes) {
      if (values.actor && values.actor !== actor) continue
      if (values.route && values.route !== dimension) continue
      await run(browser, port, actor, dimension)
    }
  } finally {
    await browser?.close()
    await server.close()
  }
}
