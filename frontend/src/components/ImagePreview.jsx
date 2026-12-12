import { LoaderCircle } from 'lucide-react'
import useImageSize from '../hooks/useImageSize'

/** Khung hiển thị một ảnh kèm thông tin kích thước, dung lượng, định dạng. */
export default function ImagePreview({ title, image, loading = false, children }) {
  const dims = useImageSize(image.url)
  const format = image.blob.type.replace('image/', '').toUpperCase()

  return (
    <figure className="flex min-w-0 flex-col overflow-hidden rounded-2xl border border-white/5 bg-zinc-900/60 shadow-2xl shadow-black/40 backdrop-blur">
      <figcaption className="flex items-center justify-between gap-2 border-b border-white/5 px-4 py-2.5 text-sm">
        <span className="font-semibold">{title}</span>
        <span className="truncate text-xs text-zinc-400">
          {dims && `${dims.w}×${dims.h}px · `}
          {(image.blob.size / 1024).toFixed(0)} KB · {format}
        </span>
      </figcaption>
      <div className="checkerboard relative grid min-h-64 flex-1 place-items-center p-4">
        {children ?? (
          <img
            src={image.url}
            alt={title}
            className="max-h-[65vh] max-w-full object-contain"
          />
        )}
        {loading && (
          <div className="absolute inset-0 grid place-items-center bg-zinc-950/60 backdrop-blur-sm">
            <LoaderCircle className="size-10 animate-spin text-indigo-400" aria-label="Đang xử lý" />
          </div>
        )}
      </div>
    </figure>
  )
}
