const API_BASE = 'http://127.0.0.1:8000'

const crops = [
  {name:'Tomatoes', telugu:'టమాటాలు', location:'Guntur, AP', distance:'12 km', price:38, unit:'kg', quantity:'2.4 tonnes', grade:'Premium', image:'https://images.unsplash.com/photo-1592924357228-91a4daadcfea?auto=format&fit=crop&w=900&q=85', seller:'Ramesh Reddy'},
  {name:'Red onions', telugu:'ఎర్ర ఉల్లిపాయలు', location:'Nashik, MH', distance:'148 km', price:32, unit:'kg', quantity:'1.8 tonnes', grade:'Grade A', image:'https://images.unsplash.com/photo-1618512496248-a07fe83aa8cb?auto=format&fit=crop&w=900&q=85', seller:'Patil Farms'},
  {name:'Green chillies', telugu:'పచ్చి మిరపకాయలు', location:'Warangal, TS', distance:'68 km', price:46, unit:'kg', quantity:'860 kg', grade:'Fresh', image:'https://images.unsplash.com/photo-1583119022894-4e5dd8cfb2e9?auto=format&fit=crop&w=900&q=85', seller:'S. Lakshmi'},
  {name:'Pomegranates', telugu:'దానిమ్మలు', location:'Anantapur, AP', distance:'210 km', price:84, unit:'kg', quantity:'3.2 tonnes', grade:'Premium', image:'https://images.unsplash.com/photo-1541344999736-83eca272f6fc?auto=format&fit=crop&w=900&q=85', seller:'Green Valley Co-op'}
]

const app = document.getElementById('app')
app.innerHTML = `
<div class="app-shell">
<header class="topbar">
<a class="brand" href="#"><span class="brand-mark">◉</span><span>FarmBridge <b>AI</b></span></a>
<nav class="nav-links"><a class="active" href="#market">Market</a><a href="#orders">Orders</a><a href="#insights">Price insights</a><a href="#dashboard">Dashboard</a></nav>
<div class="header-actions"><button class="language" id="language">TE</button><button class="profile-button"><span>AR</span><div><b>Anitha Rao</b><small>Buyer</small></div></button></div>
</header>
<main>
<section class="market-heading"><div><p class="eyebrow">Direct farm marketplace</p><h1>Fresh from nearby farms</h1></div><button class="primary-button">+ List a crop</button></section>
<section class="search-panel"><label class="search-box">⌕ <input id="search" placeholder="Search crops, farms or locations"></label><label class="location-box">● <span><small>Delivering to</small><b>Vijayawada, AP</b></span></label><button class="filter-button">≡ Filters <span>2</span></button></section>
<section class="category-row">${['All crops','Vegetables','Fruits','Grains','Pulses','Spices'].map((item,i)=>`<button class="${i===0?'selected':''}">${item}</button>`).join('')}</section>
<section class="market-layout"><div class="crop-grid" id="cropGrid"></div>
<aside class="insights-panel" id="insights"><div class="panel-heading"><div><p>Market pulse</p><h2>Price insights</h2></div><span class="live-dot">Live</span></div><div class="price-feature"><span>Tomato · Guntur</span><strong>₹38<small>/kg</small></strong><div class="trend"><span>↑ 6.2%</span><small>this week</small></div></div><div class="mini-chart">${[36,42,39,48,45,58,54,66,62,72,68,76].map(h=>`<i style="height:${h}%"></i>`).join('')}</div><div class="range-row"><span>Predicted range</span><strong>₹36–₹42</strong></div><div class="ai-note"><span>AI</span><p><b>Good time to sell</b><br>Demand is up 14% in your delivery radius.</p></div></aside></section>
</main></div>`

function mapApiListing(item) {
  const visual = crops.find(crop => crop.name.toLowerCase() === item.name.toLowerCase())
  return {
    name: item.name,
    telugu: visual?.telugu || '',
    location: item.location,
    distance: visual?.distance || 'Nearby',
    price: item.price_per_kg,
    unit: 'kg',
    quantity: `${(item.quantity_kg / 1000).toFixed(1)} tonnes`,
    grade: visual?.grade || 'Fresh',
    image: visual?.image || crops[0].image,
    seller: item.seller
  }
}

function render(items){
  document.getElementById('cropGrid').innerHTML = items.map(crop=>`
  <article class="crop-card"><div class="crop-image-wrap"><img src="${crop.image}" alt="${crop.name}"><span class="grade-badge">${crop.grade}</span><button class="heart-button">♡</button></div>
  <div class="crop-body"><div class="crop-title"><div><h2>${crop.name}</h2><p>${crop.telugu}</p></div><span class="fresh"><i></i> Available</span></div>
  <div class="seller-row"><span class="seller-avatar">●</span><span>${crop.seller}</span><span class="distance">${crop.distance}</span></div><div class="crop-location">● ${crop.location}</div>
  <div class="crop-footer"><div><strong>₹${crop.price}</strong><span> / ${crop.unit}</span><small>${crop.quantity} available</small></div><button>View offer</button></div></div></article>`).join('')
}
let liveCrops = crops

async function loadListings() {
  const grid = document.getElementById('cropGrid')
  grid.innerHTML = '<p class="crop-loading">Loading live listings...</p>'
  try {
    const response = await fetch(`${API_BASE}/api/v1/listings`)
    if (!response.ok) throw new Error(`API returned ${response.status}`)
    const listings = await response.json()
    liveCrops = listings.map(mapApiListing)
    render(liveCrops)
  } catch (error) {
    grid.innerHTML = `<p class="crop-loading crop-error">Could not connect to backend: ${error.message}</p>`
  }
}

loadListings()

document.getElementById('search').addEventListener('input',(event)=>{
  const term=event.target.value.toLowerCase()
  render(liveCrops.filter(c=>c.name.toLowerCase().includes(term)||c.location.toLowerCase().includes(term)||c.telugu.includes(term)))
})

document.getElementById('language').addEventListener('click',(event)=>{event.target.textContent=event.target.textContent==='TE'?'EN':'TE'})
