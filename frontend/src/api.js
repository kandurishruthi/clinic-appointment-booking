// const API = import.meta.env.VITE_API_URL || '/api'
// export async function request(path, options = {}) {
//   const token = localStorage.getItem('token')
//   const response = await fetch(`${API}${path}`, {
//     ...options,
//     headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers }
//   })
//   const data = response.status === 204 ? null : await response.json()
//   if (!response.ok) throw new Error(data?.detail || 'Something went wrong')
//   return data
// }

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export async function request(path, options = {}) {
  const token = localStorage.getItem('token');

  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  const text = await response.text();

  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error(`Invalid server response (${response.status})`);
    }
  }

  if (!response.ok) {
    throw new Error(data?.detail || `Request failed (${response.status})`);
  }

  return data;
}
