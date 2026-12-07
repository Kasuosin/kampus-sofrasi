import { useEffect, useState } from 'react'

/**
 * Sunucu saatine hizalanmış geri sayım. Kullanıcının cihaz saati yanlış olsa bile süre doğru
 * gösterilir: offset = sunucu_saati - cihaz_saati (veri alındığı an).
 */
export default function useCountdown(expiresAt, serverTime, fetchedAt) {
  const offset = serverTime ? new Date(serverTime).getTime() - fetchedAt : 0
  const target = expiresAt ? new Date(expiresAt).getTime() : null
  const [remaining, setRemaining] = useState(() => (target ? target - (Date.now() + offset) : 0))

  useEffect(() => {
    if (!target) return undefined
    const tick = () => setRemaining(target - (Date.now() + offset))
    tick()
    const id = setInterval(tick, 1000)
    return () => clearInterval(id)
  }, [target, offset])

  return target ? Math.max(0, remaining) : 0
}
