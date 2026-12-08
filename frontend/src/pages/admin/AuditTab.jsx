import { useCallback, useEffect, useState } from 'react'

import { listAuditLogs } from '../../api/admin'
import { formatDateTime } from '../../utils/format'
import { Btn, Card, LoadState, Table, Td } from './common'
import { ACTION_LABELS, useLoadState } from './helpers'

const PAGE = 50

export default function AuditTab() {
  const [action, setAction] = useState('')
  const [suspicious, setSuspicious] = useState(false)
  const [offset, setOffset] = useState(0)
  const [rows, setRows] = useState([])
  const ls = useLoadState()
  const { track } = ls

  const load = useCallback(() => {
    track(listAuditLogs({ action: action || undefined, suspicious: suspicious || undefined, limit: PAGE, offset })).then((r) => r && setRows(r))
  }, [action, suspicious, offset, track])
  useEffect(() => {
    load()
  }, [load])

  return (
    <Card
      title="İşlem geçmişi"
      actions={
        <div className="flex flex-wrap items-center gap-3">
        <label className="inline-flex items-center gap-1.5 text-sm text-gray-700">
          <input
            type="checkbox"
            checked={suspicious}
            onChange={(e) => {
              setOffset(0)
              setSuspicious(e.target.checked)
            }}
          />
          Yalnızca şüpheli işlemler
        </label>
        <select
          aria-label="İşlem türü"
          value={action}
          onChange={(e) => {
            setOffset(0)
            setAction(e.target.value)
          }}
          className="rounded-lg border border-gray-300 px-3 py-1.5 text-sm"
        >
          <option value="">Tüm işlemler</option>
          {Object.entries(ACTION_LABELS).map(([k, v]) => (
            <option key={k} value={k}>{v}</option>
          ))}
        </select>
        </div>
      }
    >
      <LoadState state={ls} onRetry={load} />
      <Table head={['Zaman', 'İşlem', 'Yapan', 'Kayıt', 'Ayrıntı']} empty="Kayıt yok.">
        {rows.map((l) => (
          <tr key={l.id}>
            <Td className="whitespace-nowrap">{formatDateTime(l.created_at)}</Td>
            <Td>{ACTION_LABELS[l.action] || l.action}</Td>
            <Td>{l.actor_name || 'Sistem'}</Td>
            <Td className="text-xs text-gray-500">{l.entity_type || ''}</Td>
            <Td className="max-w-xs truncate font-mono text-xs text-gray-600" title={l.details ? JSON.stringify(l.details) : ''}>
              {l.details ? JSON.stringify(l.details) : ''}
            </Td>
          </tr>
        ))}
      </Table>
      <div className="mt-3 flex justify-between">
        <Btn variant="secondary" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Önceki</Btn>
        <Btn variant="secondary" disabled={rows.length < PAGE} onClick={() => setOffset(offset + PAGE)}>Sonraki</Btn>
      </div>
    </Card>
  )
}
