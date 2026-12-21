export function validateEbsOrigin(origin: string): URL {
  const base = new URL(origin)
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(base.hostname)
  if ((base.protocol !== 'https:' && !(base.protocol === 'http:' && local)) ||
      base.username || base.password || base.pathname !== '/' || base.search || base.hash) {
    throw new Error('Invalid EBS origin')
  }
  return base
}
