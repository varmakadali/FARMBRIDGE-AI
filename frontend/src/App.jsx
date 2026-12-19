import { useMemo, useState } from 'react'
import { Bell, ChevronDown, Heart, Languages, MapPin, Search, SlidersHorizontal, Sprout, UserRound } from 'lucide-react'

const crops = [
  { name: 'Tomatoes', telugu: 'టమాటాలు', location: 'Guntur, AP', distance: '12 km', price: 38, unit: 'kg', quantity: '2.4 tonnes', grade: 'Premium', image: 'https://images.unsplash.com/photo-1592924357228-91a4daadcfea?auto=format&fit=crop&w=900&q=85', seller: 'Ramesh Reddy' },
  { name: 'Red onions', telugu: 'ఎర్ర ఉల్లిపాయలు', location: 'Nashik, MH', distance: '148 km', price: 32, unit: 'kg', quantity: '1.8 tonnes', grade: 'Grade A', image: 'https://images.unsplash.com/photo-1618512496248-a07fe83aa8cb?auto=format&fit=crop&w=900&q=85', seller: 'Patil Farms' },
  { name: 'Green chillies', telugu: 'పచ్చి మిరపకాయలు', location: 'Warangal, TS', distance: '68 km', price: 46, unit: 'kg', quantity: '860 kg', grade: 'Fresh', image: 'https://images.unsplash.com/photo-1583119022894-4e5dd8cfb2e9?auto=format&fit=crop&w=900&q=85', seller: 'S. Lakshmi' },
  { name: 'Pomegranates', telugu: 'దానిమ్మలు', location: 'Anantapur, AP', distance: '210 km', price: 84, unit: 'kg', quantity: '3.2 tonnes', grade: 'Premium', image: 'https://images.unsplash.com/photo-1541344999736-83eca272f6fc?auto=format&fit=crop&w=900&q=85', seller: 'Green Valley Co-op' },
]

function App() {
  const [language, setLanguage] = useState('EN')
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('All crops')
  const [saved, setSaved] = useState([])

  const filtered = useMemo(() => crops.filter((crop) => crop.name.toLowerCase().includes(query.toLowerCase()) || crop.telugu.includes(query)), [query])

  const toggleSaved = (name) => setSaved((items) => items.includes(name) ? items.filter((item) => item !== name) : [...items, name])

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
          <button className="profile-button"><span>AR</span><div><b>Anitha Rao</b><small>Buyer</small></div><ChevronDown size={15} /></button>
        </div>
      </header>

      <main>
        <section className="market-heading" id="market">
          <div>
            <p className="eyebrow">Direct farm marketplace</p>
            <h1>Fresh from nearby farms</h1>
          </div>
          <button className="primary-button">+ List a crop</button>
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
            {filtered.map((crop) => (
              <article className="crop-card" key={crop.name}>
                <div className="crop-image-wrap">
                  <img src={crop.image} alt={crop.name} />
                  <span className="grade-badge">{crop.grade}</span>
                  <button className={`heart-button ${saved.includes(crop.name) ? 'saved' : ''}`} onClick={() => toggleSaved(crop.name)} aria-label="Save crop"><Heart size={18} fill={saved.includes(crop.name) ? 'currentColor' : 'none'} /></button>
                </div>
                <div className="crop-body">
                  <div className="crop-title"><div><h2>{crop.name}</h2><p>{crop.telugu}</p></div><span className="fresh"><i /> Available</span></div>
                  <div className="seller-row"><span className="seller-avatar"><UserRound size={14} /></span><span>{crop.seller}</span><span className="distance">{crop.distance}</span></div>
                  <div className="crop-location"><MapPin size={14} /> {crop.location}</div>
                  <div className="crop-footer">
                    <div><strong>₹{crop.price}</strong><span> / {crop.unit}</span><small>{crop.quantity} available</small></div>
                    <button>View offer</button>
                  </div>
                </div>
              </article>
            ))}
          </div>

          <aside className="insights-panel" id="insights">
            <div className="panel-heading"><div><p>Market pulse</p><h2>Price insights</h2></div><span className="live-dot">Live</span></div>
            <div className="price-feature">
              <span>Tomato · Guntur</span>
              <strong>₹38<small>/kg</small></strong>
              <div className="trend"><span>↑ 6.2%</span><small>this week</small></div>
            </div>
            <div className="mini-chart" aria-label="Tomato price trend">
              {[36, 42, 39, 48, 45, 58, 54, 66, 62, 72, 68, 76].map((height, index) => <i key={index} style={{ height: `${height}%` }} />)}
            </div>
            <div className="range-row"><span>Predicted range</span><strong>₹36–₹42</strong></div>
            <div className="ai-note"><span>AI</span><p><b>Good time to sell</b><br />Demand is up 14% in your delivery radius.</p></div>
          </aside>
        </section>
      </main>
    </div>
  )
}

export default App
