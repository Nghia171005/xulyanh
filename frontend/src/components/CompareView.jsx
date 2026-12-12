import { ChevronsLeftRight } from 'lucide-react'
import { useState } from 'react'

/**
 * So sánh trước/sau trên cùng một khung: ảnh sau phủ lên ảnh trước, chỉ hiện phần bên phải
 * đường chia. Kéo đường chia (hoặc dùng phím mũi tên) để đổi vị trí.
 */
export default function CompareView({ before, after, filter }) {
  const [pos, setPos] = useState(50)
  return (
    <div className="relative grid select-none">
      <img src={before} alt="Ảnh gốc" className="col-start-1 row-start-1 max-h-[65vh] max-w-full object-contain" />
      <img
        src={after}
        alt="Ảnh sau xử lý"
        style={{ clipPath: `inset(0 0 0 ${pos}%)`, filter }}
        className="col-start-1 row-start-1 max-h-[65vh] max-w-full object-contain"
      />
      <div className="pointer-events-none absolute inset-y-0 w-0.5 bg-white/90 shadow-[0_0_8px_rgba(0,0,0,.6)]" style={{ left: `${pos}%` }}>
        <span className="absolute top-1/2 left-1/2 grid size-8 -translate-1/2 place-items-center rounded-full bg-white text-zinc-900 shadow-lg">
          <ChevronsLeftRight className="size-4" />
        </span>
      </div>
      <span className="pointer-events-none absolute top-2 left-2 rounded-md bg-black/60 px-2 py-0.5 text-xs">Trước</span>
      <span className="pointer-events-none absolute top-2 right-2 rounded-md bg-black/60 px-2 py-0.5 text-xs">Sau</span>
      <input
        type="range"
        min={0}
        max={100}
        value={pos}
        onChange={(e) => setPos(Number(e.target.value))}
        aria-label="Vị trí đường so sánh"
        className="absolute inset-0 h-full cursor-ew-resize opacity-0"
      />
    </div>
  )
}
