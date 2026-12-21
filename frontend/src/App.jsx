import { useEffect, useMemo, useState } from 'react'
import { Bell, ChevronDown, Heart, Languages, MapPin, Search, SlidersHorizontal, Sprout, UserRound, X } from 'lucide-react'

const cropImages = {
  tomatoes: 'https://images.unsplash.com/photo-1592924357228-91a4daadcfea?auto=format&fit=crop&w=900&q=85',
  onions: 'https://images.unsplash.com/photo-1618512496248-a07fe83aa8cb?auto=format&fit=crop&w=900&q=85',
  rice: 'https://images.unsplash.com/photo-1586201375761-83865001e31c?auto=format&fit=crop&w=900&q=85',
  wheat: 'https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?auto=format&fit=crop&w=900&q=85',
}

const teluguNames = {
  tomatoes: 'టమాటాలు', onions: 'ఉల్లిపాయలు', rice: 'బియ్యం', wheat: 'గోధుమ', chillies: 'మిరపకాయలు',
}

async function api(path, options = {}) {
  let account = null
  try { account = JSON.parse(localStorage.getItem('farmbridge_account') || 'null') } catch {}
  const headers = {
    'Content-Type': 'application/json',
    ...(account?.token ? { Authorization: `Bearer ${account.token}` } : {}),
    ...(options.headers || {}),
  }
  const response = await fetch(path, {
    ...options,
    headers,
  })
  const body = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(body.detail || 'Request failed')
  return body
}

function App() {
  const [language, setLanguage] = useState('EN')
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('All crops')
  const [saved, setSaved] = useState([])
  const [crops, setCrops] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [modal, setModal] = useState(null)
  const [selectedCrop, setSelectedCrop] = useState(null)
  const [dashboard, setDashboard] = useState(null)
  const [orders, setOrders] = useState([])
  const [insight, setInsight] = useState(null)
  const [notice, setNotice] = useState('')
  const [account, setAccount] = useState(() => {
    try { return JSON.parse(localStorage.getItem('farmbridge_account') || 'null') } catch { return null }
  })
  const [authMode, setAuthMode] = useState('register')

  const loadMarketplace = async () => {
    setLoading(true)
    setError('')
    try {
      const listings = await api(`/api/v1/listings${query ? `?search=${encodeURIComponent(query)}` : ''}`)
      setCrops(listings)
      if (account) {
        const [stats, orderRows] = await Promise.all([
          api('/api/v1/dashboard'),
          api('/api/v1/orders'),
        ])
        setDashboard(stats)
        setOrders(orderRows)
      }
      if (listings[0]) {
        setInsight(await api(`/api/v1/ai/prices/${encodeURIComponent(listings[0].name)}`))
      }
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadMarketplace() }, [])
  useEffect(() => {
    const timer = setTimeout(loadMarketplace, 300)
    return () => clearTimeout(timer)
  }, [query, account])

  const filtered = useMemo(() => crops.filter((crop) => {
    const telugu = teluguNames[crop.name.toLowerCase().split(' ')[0]] || ''
    return crop.name.toLowerCase().includes(query.toLowerCase()) || crop.location.toLowerCase().includes(query.toLowerCase()) || telugu.includes(query)
  }), [crops, query])

  const toggleSaved = (name) => setSaved((items) => items.includes(name) ? items.filter((item) => item !== name) : [...items, name])

  const openBuyerOrder = (crop) => {
    if (!account) {
      setNotice('Login as a buyer to place an order')
      setModal('auth')
      setAuthMode('login')
      return
    }
    if (account.role !== 'buyer') {
      setNotice('Only buyer accounts can place orders')
      return
    }
    setSelectedCrop(crop)
    setModal('order')
  }

  const openCropListing = () => {
    if (!account) {
      setNotice('Login as a farmer to list a crop')
      setModal('auth')
      setAuthMode('login')
      return
    }
    if (account.role !== 'farmer') {
      setNotice('Only farmer accounts can list crops')
      return
    }
    setModal('crop')
  }

  const submitCrop = async (event) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    try {
      await api('/api/v1/listings', {
        method: 'POST',
        body: JSON.stringify({
          name: form.get('name'),
          location: form.get('location'),
          quantity_kg: Number(form.get('quantity_kg')),
          price_per_kg: Number(form.get('price_per_kg')),
          seller: form.get('seller'),
        }),
      })
      setNotice('Crop listing created')
      setModal(null)
      await loadMarketplace()
    } catch (requestError) {
      setNotice(requestError.message)
    }
  }

  const submitAuth = async (event) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const role = form.get('role')
    const payload = {
      name: form.get('name'),
      email: form.get('email'),
      password: form.get('password'),
      location: form.get('location'),
      phone: form.get('phone') || null,
    }
    try {
      const account = role === 'farmer'
        ? await api('/api/v1/auth/farmer/register', { method: 'POST', body: JSON.stringify(payload) })
        : await api('/api/v1/auth/buyer/register', { method: 'POST', body: JSON.stringify(payload) })
      localStorage.setItem('farmbridge_account', JSON.stringify(account))
      setAccount(account)
      setNotice(`${account.role || role} account ready`)
      setModal(null)
    } catch (requestError) {
      setNotice(requestError.message)
    }
  }

  const submitLogin = async (event) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    try {
      const loggedIn = await api('/api/v1/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email: form.get('email'), password: form.get('password') }),
      })
      localStorage.setItem('farmbridge_account', JSON.stringify(loggedIn))
      setAccount(loggedIn)
      setNotice(`Logged in as ${loggedIn.role}`)
      setModal(null)
      await loadMarketplace()
    } catch (requestError) {
      setNotice(requestError.message)
    }
  }

  const logout = () => {
    localStorage.removeItem('farmbridge_account')
    setAccount(null)
    setDashboard(null)
    setOrders([])
    setNotice('Logged out')
  }

  const submitOrder = async (event) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    try {
      await api('/api/v1/orders', {
        method: 'POST',
        body: JSON.stringify({
          crop_id: selectedCrop.id,
          quantity_kg: Number(form.get('quantity_kg')),
        }),
      })
      setNotice('Order placed')
      setModal(null)
      await loadMarketplace()
    } catch (requestError) {
      setNotice(requestError.message)
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#"><span className="brand-mark"><Sprout size={21} /></span><span>FarmBridge <b>AI</b></span></a>
        <nav className="nav-links" aria-label="Primary navigation">
          <a className="active" href="#market">Market</a>
          <a href="#orders">Orders</a>
          <a href="#insights">Price insights</a>
          <a href="#dashboard">Dashboard</a>
        </nav>
        <div className="header-actions">
          <button className="language" onClick={() => setLanguage(language === 'EN' ? 'TE' : 'EN')}><Languages size={16} />{language}<ChevronDown size={14} /></button>
          <button className="icon-button" aria-label="Notifications"><Bell size={19} /><span className="notification-dot" /></button>
          <button className="profile-button" onClick={() => account ? logout() : setModal('auth')}><span>{account ? account.name.slice(0, 2).toUpperCase() : 'FB'}</span><div><b>{account ? account.name : 'Join FarmBridge'}</b><small>{account ? `${account.role} · Logout` : 'Farmer / Buyer'}</small></div><ChevronDown size={15} /></button>
        </div>
      </header>

      <main>
        <section className="market-heading" id="market">
          <div>
            <p className="eyebrow">Direct farm marketplace</p>
            <h1>Fresh from nearby farms</h1>
          </div>
          <button className="primary-button" onClick={openCropListing}>+ List a crop</button>
        </section>

        <section className="search-panel">
          <label className="search-box"><Search size={20} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search crops, farms or locations" /></label>
          <label className="location-box"><MapPin size={18} /><span><small>Delivering to</small><b>Vijayawada, AP</b></span><ChevronDown size={15} /></label>
          <button className="filter-button"><SlidersHorizontal size={18} /> Filters <span>2</span></button>
        </section>

        <section className="category-row" aria-label="Crop categories">
          {['All crops', 'Vegetables', 'Fruits', 'Grains', 'Pulses', 'Spices'].map((item) => (
            <button key={item} className={category === item ? 'selected' : ''} onClick={() => setCategory(item)}>{item}</button>
          ))}
        </section>

        <section className="market-layout">
          <div className="crop-grid">
            {loading && <div className="crop-loading">Loading live marketplace...</div>}
            {!loading && error && <div className="crop-loading crop-error">{error}</div>}
            {!loading && !error && filtered.length === 0 && <div className="crop-loading">No crops match your search.</div>}
            {filtered.map((crop) => {
              const imageKey = crop.name.toLowerCase().split(' ')[0]
              return (
              <article className="crop-card" key={crop.id}>
                <div className="crop-image-wrap">
                  <img src={cropImages[imageKey] || 'https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=900&q=85'} alt={crop.name} />
                  <span className="grade-badge">Live listing</span>
                  <button className={`heart-button ${saved.includes(crop.name) ? 'saved' : ''}`} onClick={() => toggleSaved(crop.name)} aria-label="Save crop"><Heart size={18} fill={saved.includes(crop.name) ? 'currentColor' : 'none'} /></button>
                </div>
                <div className="crop-body">
                  <div className="crop-title"><div><h2>{crop.name}</h2><p>{teluguNames[crop.name.toLowerCase().split(' ')[0] || ''] || ''}</p></div><span className="fresh"><i /> Available</span></div>
                  <div className="seller-row"><span className="seller-avatar"><UserRound size={14} /></span><span>{crop.seller}</span><span className="distance">Live stock</span></div>
                  <div className="crop-location"><MapPin size={14} /> {crop.location}</div>
                  <div className="crop-footer">
                    <div><strong>₹{crop.price_per_kg}</strong><span> / kg</span><small>{crop.quantity_kg} kg available</small></div>
                    <button onClick={() => openBuyerOrder(crop)}>Place order</button>
                  </div>
                </div>
              </article>
              )
            })}
          </div>

          <aside className="insights-panel" id="insights">
            <div className="panel-heading"><div><p>Market pulse</p><h2>Price insights</h2></div><span className="live-dot">Live</span></div>
            <div className="price-feature">
              <span>{crops[0]?.name || 'Market'} · {crops[0]?.location || 'India'}</span>
              <strong>₹{insight?.current_average ?? crops[0]?.price_per_kg ?? '--'}<small>/kg</small></strong>
              <div className="trend"><span>↑ 6.2%</span><small>this week</small></div>
            </div>
            <div className="mini-chart" aria-label="Tomato price trend">
              {[36, 42, 39, 48, 45, 58, 54, 66, 62, 72, 68, 76].map((height, index) => <i key={index} style={{ height: `${height}%` }} />)}
            </div>
            <div className="range-row"><span>Predicted range</span><strong>{insight?.suggested_range ? `₹${insight.suggested_range[0]}–₹${insight.suggested_range[1]}` : 'Collecting data'}</strong></div>
            <div className="ai-note"><span>AI</span><p><b>Good time to sell</b><br />Demand is up 14% in your delivery radius.</p></div>
          </aside>
        </section>
        <section className="dashboard-strip" id="dashboard">
          <div><span>Farmers</span><strong>{dashboard?.farmers ?? '--'}</strong></div>
          <div><span>Buyers</span><strong>{dashboard?.buyers ?? '--'}</strong></div>
          <div><span>Active listings</span><strong>{dashboard?.active_listings ?? '--'}</strong></div>
          <div><span>Orders placed</span><strong>{dashboard?.orders_placed ?? '--'}</strong></div>
          <div><span>Stock kg</span><strong>{dashboard?.quantity_kg ?? '--'}</strong></div>
        </section>

        <section className="orders-section" id="orders">
          <div className="panel-heading"><div><p>Transactions</p><h2>Recent orders</h2></div></div>
          {orders.length === 0 ? <p className="empty-orders">No orders placed yet.</p> : (
            <div className="order-table">
              {orders.slice(0, 8).map((order) => (
                <div className="order-row" key={order.id}><b>#{order.id}</b><span>{order.crop}</span><span>{order.quantity_kg} kg</span><span>₹{order.total_price}</span><span>{order.delivery_status}</span></div>
              ))}
            </div>
          )}
        </section>

        {notice && <div className="notice-toast">{notice}<button onClick={() => setNotice('')} aria-label="Dismiss"><X size={14} /></button></div>}

        {modal && (
          <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && setModal(null)}>
            <div className="modal-panel">
              <button className="modal-close" onClick={() => setModal(null)} aria-label="Close"><X size={18} /></button>
              {modal === 'crop' && (
                <form onSubmit={submitCrop} className="modal-form">
                  <p className="eyebrow">Farmer listing</p><h2>List an available crop</h2>
                  <label>Crop name<input name="name" required placeholder="Tomatoes" /></label>
                  <label>Location<input name="location" required placeholder="Guntur, AP" /></label>
                  <label>Quantity (kg)<input name="quantity_kg" type="number" min="0.1" step="0.1" required /></label>
                  <label>Price per kg<input name="price_per_kg" type="number" min="0.1" step="0.1" required /></label>
                  <label>Seller name<input name="seller" required placeholder="Farmer name" /></label>
                  <button className="primary-button" type="submit">Create listing</button>
                </form>
              )}
              {modal === 'auth' && (
                <div>
                  <div className="auth-tabs"><button className={authMode === 'register' ? 'selected' : ''} onClick={() => setAuthMode('register')}>Register</button><button className={authMode === 'login' ? 'selected' : ''} onClick={() => setAuthMode('login')}>Login</button></div>
                  {authMode === 'register' ? (
                    <form onSubmit={submitAuth} className="modal-form">
                      <p className="eyebrow">Account</p><h2>Join FarmBridge</h2>
                      <label>Account role<select name="role"><option value="buyer">Buyer</option><option value="farmer">Farmer</option></select></label>
                      <label>Full name<input name="name" required /></label>
                      <label>Email<input name="email" type="email" required /></label>
                      <label>Password<input name="password" type="password" minLength="8" required /></label>
                      <label>Location<input name="location" required /></label>
                      <label>Phone<input name="phone" /></label>
                      <button className="primary-button" type="submit">Create account</button>
                    </form>
                  ) : (
                    <form onSubmit={submitLogin} className="modal-form">
                      <p className="eyebrow">Secure login</p><h2>Welcome back</h2>
                      <label>Email<input name="email" type="email" required /></label>
                      <label>Password<input name="password" type="password" required /></label>
                      <button className="primary-button" type="submit">Login</button>
                    </form>
                  )}
                </div>
              )}
              {modal === 'order' && selectedCrop && (
                <form onSubmit={submitOrder} className="modal-form">
                  <p className="eyebrow">Place order</p><h2>{selectedCrop.name}</h2>
                  <p className="order-summary">₹{selectedCrop.price_per_kg} per kg · {selectedCrop.quantity_kg} kg available</p>
                  <label>Quantity (kg)<input name="quantity_kg" type="number" min="0.1" step="0.1" required /></label>
                  <button className="primary-button" type="submit">Place order</button>
                </form>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

export default App
