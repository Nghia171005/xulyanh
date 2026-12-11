import axios from 'axios'

// Axios instance dùng chung; địa chỉ backend lấy từ biến môi trường VITE_API_URL.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 60000,
})

/**
 * Gửi ảnh + tham số tới endpoint xử lý, nhận về ảnh kết quả (Blob).
 * @param {string} endpoint  ví dụ '/resize'
 * @param {Blob} image       ảnh hiện tại
 * @param {object} params    các tham số form (width, height, ...)
 */
export async function processImage(endpoint, image, params = {}) {
  const form = new FormData()
  form.append('file', image, 'image')
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') form.append(key, value)
  })
  try {
    const res = await api.post(endpoint, form, { responseType: 'blob' })
    return res.data
  } catch (err) {
    throw new Error(await readErrorMessage(err))
  }
}

// Body lỗi cũng là Blob (vì responseType: 'blob') -> đọc ra JSON để lấy thông báo từ FastAPI.
async function readErrorMessage(err) {
  if (!err.response) return 'Không kết nối được tới máy chủ.'
  try {
    const { detail } = JSON.parse(await err.response.data.text())
    if (Array.isArray(detail)) return detail.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join('; ')
    return detail || 'Xử lý ảnh thất bại.'
  } catch {
    return `Lỗi máy chủ (${err.response.status}).`
  }
}
