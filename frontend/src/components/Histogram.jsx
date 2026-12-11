import { useEffect, useState } from 'react'

/** Histogram độ sáng (Y = 0.299R + 0.587G + 0.114B) của ảnh, tính ngay trên trình duyệt. */
export default function Histogram({ url }) {
  const [bins, setBins] = useState(null)

  useEffect(() => {
    let alive = true
    const img = new Image()
    img.onload = () => {
      // Thu nhỏ còn tối đa 256px cạnh dài: hình dạng histogram gần như không đổi mà tính nhanh hơn nhiều.
      const s = Math.min(1, 256 / Math.max(img.width, img.height))
      const canvas = document.createElement('canvas')
      canvas.width = Math.max(1, Math.round(img.width * s))
      canvas.height = Math.max(1, Math.round(img.height * s))
      const ctx = canvas.getContext('2d')
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      const { data } = ctx.getImageData(0, 0, canvas.width, canvas.height)
      const counts = new Array(256).fill(0)
      for (let i = 0; i < data.length; i += 4) {
        counts[Math.round(0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2])]++
      }
      if (alive) setBins(counts)
    }
    img.src = url
    return () => {
      alive = false
    }
  }, [url])

  if (!bins) return <div className="h-24 rounded-lg bg-zinc-950" />
  const max = Math.max(...bins) || 1
  const path = bins.map((c, i) => `M${i} 100V${100 - (c / max) * 100}`).join('')
  return (
    <figure className="space-y-1">
      <svg viewBox="0 0 256 100" preserveAspectRatio="none" className="h-24 w-full rounded-lg bg-zinc-950" role="img" aria-label="Histogram độ sáng của ảnh hiện tại">
        <path d={path} stroke="#818cf8" strokeWidth="1" />
      </svg>
      <figcaption className="flex justify-between text-xs text-zinc-500">
        <span>0 (tối)</span>
        <span>Histogram ảnh hiện tại</span>
        <span>255 (sáng)</span>
      </figcaption>
    </figure>
  )
}
