import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test } from 'vitest'
import { ExtensionView } from './ExtensionView'

test('renders the view title as the main heading', () => {
  const markup = renderToStaticMarkup(<ExtensionView title="FACEIT match overlay" />)

  expect(markup).toContain('<h1>FACEIT match overlay</h1>')
})
