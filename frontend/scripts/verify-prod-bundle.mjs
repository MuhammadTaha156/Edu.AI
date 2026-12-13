// Fails if the production build (dist/) contains anything from the development-only tools.
// Run after `npm run build`:  npm run verify:bundle
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const DIST = fileURLToPath(new URL('../dist', import.meta.url))

// Each entry is text that must NOT appear in any built file, with why.
const FORBIDDEN = [
  ['eduai.devPreviewRole', 'dev layout preview storage key'],
  ['previewSignIn', 'dev preview sign-in function'],
  ['Preview as ', 'dev preview buttons on the sign-in page'],
  ['Dev layout preview', 'dev preview sidebar panel'],
  ['Component gallery', 'dev-only component gallery'],
  ['MOCK DATA', 'mock data of the component gallery'],
  ['isValidPreviewRole', 'dev preview helper'],
  ['not authentication', 'dev preview disclaimers'],
  ['Preview user', 'the preview user object'],
  ['isPreview', 'preview flag'],
  ['canPreview', 'preview capability flag'],
  ['devPreview', 'any dev preview identifier'],
]

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    return statSync(path).isDirectory() ? walk(path) : [path]
  })
}

let files
try {
  files = walk(DIST).filter((f) => /\.(js|css|html|map)$/.test(f))
} catch {
  console.error('dist/ not found. Run `npm run build` first.')
  process.exit(2)
}

const problems = []
for (const file of files) {
  const text = readFileSync(file, 'utf8')
  for (const [needle, why] of FORBIDDEN) {
    if (text.includes(needle)) problems.push(`${file.replace(DIST, 'dist')}: contains "${needle}" (${why})`)
  }
}

console.log(`Scanned ${files.length} built files for ${FORBIDDEN.length} development-only markers.`)
if (problems.length) {
  console.error('FOUND development-only code in the production build:\n' + problems.map((p) => '  - ' + p).join('\n'))
  process.exit(1)
}
console.log('OK: no development preview or gallery code is present in the production build.')
