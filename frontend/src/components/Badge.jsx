export default function Badge({ map, value }) {
  const item = map[value] || { label: value, style: 'bg-gray-100 text-gray-700' }
  return (
    <span className={`inline-block shrink-0 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ${item.style}`}>
      {item.label}
    </span>
  )
}
