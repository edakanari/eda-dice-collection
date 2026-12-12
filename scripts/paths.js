/** Resolve dependency scripts from the game route, including hosting prefixes.
 * import.meta.url may point to a versioned asset CDN on The Forge.
 */
export function diceApiURL(baseURI, getRoute) {
  return new URL(getRoute("modules/dice-so-nice/api.js"), baseURI).href;
}
