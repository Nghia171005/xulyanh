import { useEffect, useState } from 'react'

/** Đọc kích thước thật (naturalWidth/Height) của ảnh từ URL. */
export default function useImageSize(url) {
  const [size, setSize] = useState(null)
  useEffect(() => {
    if (!url) return
    const img = new Image()
    img.onload = () => setSize({ w: img.naturalWidth, h: img.naturalHeight })
    img.src = url
  }, [url])
  return size
}
