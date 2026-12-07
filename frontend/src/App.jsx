import { useEffect, useState } from 'react'
import { request } from './api'

const pretty = value => new Date(value).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })

export default function App() {
  const [user, setUser] = useState(null)
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [slots, setSlots] = useState([])
  const [appointments, setAppointments] = useState([])
  const [adminAppointments, setAdminAppointments] = useState([])
  const [slotForm, setSlotForm] = useState({ starts_at: '', ends_at: '' })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function refresh() {
    if (!localStorage.getItem('token')) return
    try {
      const [s, a] = await Promise.all([request('/slots'), request('/appointments/me')])
      setSlots(s); setAppointments(a)
      if (user?.role === 'admin') setAdminAppointments(await request('/admin/appointments'))
    } catch (e) { setError(e.message) }
  }
  useEffect(() => {
    if (localStorage.getItem('token')) request('/auth/me').then(setUser).catch(() => localStorage.removeItem('token'))
  }, [])
  useEffect(() => { if (user) refresh() }, [user])

  async function submitAuth(e) {
    e.preventDefault(); setError(''); setMessage('')
    try {
      if (mode === 'register') await request('/auth/register', { method: 'POST', body: JSON.stringify(form) })
      const result = await request('/auth/login', { method: 'POST', body: JSON.stringify({ email: form.email, password: form.password }) })
      if (import.meta.env.DEV) console.info('Access token:', result.access_token)
      localStorage.setItem('token', result.access_token); setUser(result.user); setMessage('Welcome to CarePoint.')
    } catch (e) { setError(e.message) }
  }
  async function act(fn, success) {
    setError(''); setMessage('')
    try { await fn(); setMessage(success); await refresh() } catch (e) { setError(e.message) }
  }
  function logout() { localStorage.removeItem('token'); setUser(null); setSlots([]); setAppointments([]) }

  if (!user) return <main className="auth-shell">
    <section className="auth-card">
      <div className="brand-mark">✚</div><p className="eyebrow">CAREPOINT CLINIC</p>
      <h1>Your health, <em>your time.</em></h1><p className="muted">Book and manage appointments in a few simple steps.</p>
      <div className="tabs"><button className={mode==='login'?'active':''} onClick={()=>setMode('login')}>Sign in</button><button className={mode==='register'?'active':''} onClick={()=>setMode('register')}>Create account</button></div>
      <form onSubmit={submitAuth}>
        {mode==='register' && <label>Full name<input required minLength="2" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} placeholder="Your name"/></label>}
        <label>Email address<input type="email" required value={form.email} onChange={e=>setForm({...form,email:e.target.value})} placeholder="you@example.com"/></label>
        <label>Password<input type="password" required minLength="8" value={form.password} onChange={e=>setForm({...form,password:e.target.value})} placeholder="At least 8 characters"/></label>
        <button className="primary full">{mode==='login'?'Sign in':'Create account'}</button>
      </form>
      {error && <p className="alert error">{error}</p>}
      <p className="fine">Secure appointment access · Patient portal</p>
    </section>
  </main>

  return <div className="app-shell">
    <aside className="sidebar"><div className="brand"><span>✚</span> carepoint</div><div className="profile"><div className="avatar">{user.name?.[0]?.toUpperCase()}</div><div><b>{user.name}</b><small>{user.role}</small></div></div><nav><a className="selected">▦ &nbsp; Overview</a><a href="#slots">◷ &nbsp; Available slots</a><a href="#history">▤ &nbsp; My appointments</a>{user.role==='admin'&&<a href="#admin">⚙ &nbsp; Admin</a>}</nav><button className="logout" onClick={logout}>↗ &nbsp; Sign out</button></aside>
    <main className="content">
      <header><div><p className="eyebrow">PATIENT PORTAL</p><h1>Good day, {user.name.split(' ')[0]}.</h1><p className="muted">Manage your care journey from one place.</p></div><div className="header-tag">● &nbsp; Account active</div></header>
      {message && <p className="alert success">{message}</p>}{error && <p className="alert error">{error}</p>}
      <section className="stats"><div className="stat"><span>Upcoming / booked</span><strong>{appointments.filter(a=>a.status==='booked').length}</strong><small>Your active appointments</small></div><div className="stat"><span>Available slots</span><strong>{slots.filter(s=>s.available).length}</strong><small>Ready to reserve</small></div><div className="stat"><span>All appointments</span><strong>{appointments.length}</strong><small>Your booking history</small></div></section>
      <section id="slots" className="panel"><div className="section-head"><div><p className="eyebrow">FIND A TIME</p><h2>Available appointments</h2></div><span className="count">{slots.filter(s=>s.available).length} available</span></div>
        {slots.filter(s=>s.available).length===0?<p className="empty">No future slots are available right now. Please check again later.</p>:<div className="slot-grid">{slots.filter(s=>s.available).map(slot=><article className="slot" key={slot.id}><div className="date-icon">◷</div><div><b>{pretty(slot.starts_at)}</b><small>{Math.round((new Date(slot.ends_at)-new Date(slot.starts_at))/60000)} minute appointment</small></div><button onClick={()=>act(()=>request('/appointments',{method:'POST',body:JSON.stringify({slot_id:slot.id})}),'Appointment booked successfully.')}>Book</button></article>)}</div>}
      </section>
      <section id="history" className="panel"><div className="section-head"><div><p className="eyebrow">YOUR ACTIVITY</p><h2>My appointments</h2></div></div>
        {appointments.length===0?<p className="empty">Your appointments will appear here after you make a booking.</p>:<div className="table-wrap"><table><thead><tr><th>Appointment</th><th>Duration</th><th>Status</th><th>Action</th></tr></thead><tbody>{appointments.map(a=><tr key={a.id}><td>{pretty(a.slot.starts_at)}</td><td>{Math.round((new Date(a.slot.ends_at)-new Date(a.slot.starts_at))/60000)} min</td><td><span className={`status ${a.status}`}>{a.status}</span></td><td>{a.status==='booked'?<div className="row-actions"><select aria-label={`Reschedule appointment ${a.id}`} defaultValue="" onChange={e=>{const slotId=e.target.value;if(slotId)act(()=>request(`/appointments/${a.id}/reschedule`,{method:'PATCH',body:JSON.stringify({slot_id:Number(slotId)})}),'Appointment rescheduled.')}}><option value="">Reschedule…</option>{slots.filter(s=>s.available).map(s=><option key={s.id} value={s.id}>{pretty(s.starts_at)}</option>)}</select><button className="text-button" onClick={()=>act(()=>request(`/appointments/${a.id}/cancel`,{method:'PATCH'}),'Appointment cancelled.')}>Cancel</button></div>:'—'}</td></tr>)}</tbody></table></div>}
      </section>
      {user.role==='admin'&&<section id="admin" className="panel"><div className="section-head"><div><p className="eyebrow">ADMINISTRATION</p><h2>Manage clinic slots</h2></div></div><form className="slot-form" onSubmit={e=>{e.preventDefault();act(()=>request('/slots',{method:'POST',body:JSON.stringify({starts_at:new Date(slotForm.starts_at).toISOString(),ends_at:new Date(slotForm.ends_at).toISOString()})}),'New slot created.')}}><label>Start<input type="datetime-local" required value={slotForm.starts_at} onChange={e=>setSlotForm({...slotForm,starts_at:e.target.value})}/></label><label>End<input type="datetime-local" required value={slotForm.ends_at} onChange={e=>setSlotForm({...slotForm,ends_at:e.target.value})}/></label><button className="primary">Add slot</button></form><h3>All bookings</h3><div className="table-wrap"><table><thead><tr><th>Patient ID</th><th>Slot</th><th>Status</th></tr></thead><tbody>{adminAppointments.map(a=><tr key={a.id}><td>#{a.patient_id}</td><td>{pretty(a.slot.starts_at)}</td><td><select aria-label={`Update appointment ${a.id} status`} value={a.status} onChange={e=>act(()=>request(`/admin/appointments/${a.id}/status`,{method:'PATCH',body:JSON.stringify({status:e.target.value})}),'Booking status updated.')}><option value="booked">Booked</option><option value="cancelled">Cancelled</option><option value="completed">Completed</option></select></td></tr>)}</tbody></table></div></section>}
      <footer>CarePoint Clinic · Appointment management made simple</footer>
    </main>
  </div>
}
