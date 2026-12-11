import { ImageUp } from 'lucide-react'
import { useRef, useState } from 'react'
import { ACCEPTED_TYPES } from '../hooks/useImageEditor'

/** Vùng tải ảnh: kéo-thả hoặc bấm để chọn file. */
export default function UploadZone({ onFile }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  function handleDrop(e) {
    e.preventDefault()
    setDragging(false)
    onFile(e.dataTransfer.files[0])
  }

  return (
    <button
      type="button"
      onClick={() => inputRef.current.click()}
      onDragOver={(e) => {
        e.preventDefault()
        setDragging(true)
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      className={`group flex w-full flex-col items-center justify-center gap-4 rounded-3xl border-2 border-dashed px-6 py-16 transition sm:py-24 ${
        dragging
          ? 'border-indigo-400 bg-indigo-500/10'
          : 'border-zinc-700 bg-zinc-900/50 hover:border-indigo-500/60 hover:bg-zinc-900'
      }`}
    >
      <span className="grid size-16 place-items-center rounded-2xl bg-gradient-to-br from-indigo-500 to-fuchsia-500 shadow-lg shadow-indigo-500/30 transition group-hover:scale-110">
        <ImageUp className="size-8 text-white" />
      </span>
      <span className="text-lg font-semibold">Kéo thả ảnh vào đây hoặc bấm để chọn</span>
      <span className="text-sm text-zinc-400">Hỗ trợ JPG, JPEG, PNG, WEBP · tối đa 10 MB</span>
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_TYPES.join(',')}
        className="hidden"
        onChange={(e) => {
          onFile(e.target.files[0])
          e.target.value = '' // cho phép chọn lại cùng một file
        }}
      />
    </button>
  )
}
