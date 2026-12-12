import { History } from 'lucide-react'

/** Danh sách các bước đã làm; bấm một bước để quay về ảnh ở bước đó. */
export default function HistoryPanel({ history, index, onJump, disabled }) {
  return (
    <section className="space-y-2 rounded-2xl border border-white/5 bg-zinc-900/60 p-4 backdrop-blur">
      <h2 className="flex items-center gap-2 text-sm font-semibold">
        <History className="size-4 text-indigo-400" />
        Lịch sử
        <span className="ml-auto text-xs font-normal text-zinc-500">{history.length} bước</span>
      </h2>
      <ol className="max-h-56 space-y-0.5 overflow-y-auto pr-1">
        {history.map((step, i) => (
          <li key={i}>
            <button
              type="button"
              disabled={disabled}
              onClick={() => onJump(i)}
              aria-current={i === index ? 'step' : undefined}
              className={`flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-xs transition ${
                i === index
                  ? 'bg-indigo-500/15 text-white'
                  : i > index
                    ? 'text-zinc-600 line-through hover:bg-white/5'
                    : 'text-zinc-400 hover:bg-white/5 hover:text-white'
              }`}
            >
              <span className={`size-1.5 shrink-0 rounded-full ${i === index ? 'bg-indigo-400' : 'bg-zinc-600'}`} />
              <span className="truncate">{step.label}</span>
            </button>
          </li>
        ))}
      </ol>
    </section>
  )
}
