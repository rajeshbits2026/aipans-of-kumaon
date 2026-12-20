const catalogue = {
  "pooja-thali": [
    {
      "name": "Three-compartment Pooja Thali",
      "description": "A traditional segmented thali with individually decorated sections.",
      "image": "pooja-thali-01.webp",
      "price": 800
    },
    {
      "name": "Floral Centre Thali",
      "description": "A round thali with a floral centre and fine Aipan detailing.",
      "image": "pooja-thali-02.webp",
      "price": 800
    },
    {
      "name": "Auspicious Star Thali",
      "description": "A richly patterned thali with a central Om motif.",
      "image": "pooja-thali-03.webp",
      "price": 800
    },
    {
      "name": "Pooja Thali Set",
      "description": "A coordinated set of four decorated ritual plates.",
      "image": "pooja-thali-04.webp",
      "price": 800
    },
    {
      "name": "Lotus Motif Thali",
      "description": "A circular thali with a lotus-inspired central composition.",
      "image": "pooja-thali-05.webp",
      "price": 800
    },
    {
      "name": "Swastik Motif Thali",
      "description": "A traditional auspicious design with a central Swastik motif.",
      "image": "pooja-thali-06.webp",
      "price": 800
    },
    {
      "name": "Sunburst Pooja Thali",
      "description": "A bold radial pattern with a central devotional symbol.",
      "image": "pooja-thali-07.webp",
      "price": 800
    }
  ],
  "karwa-chauth-glasses": [
    {
      "name": "Decorated Karwa Bowl",
      "description": "A festive red-and-white decorated bowl for Karwa Chauth rituals.",
      "image": "karwa-bowl-set.webp",
      "price": null,
      "priceLabel": "Please enquire"
    },
    {
      "name": "Aipan Glass – Floral Bands",
      "description": "A tall glass decorated with repeating floral and linear motifs.",
      "image": "karwa-glass-01.webp",
      "price": 400
    },
    {
      "name": "Aipan Glass – Classic",
      "description": "A second glass design with hand-painted floral detailing.",
      "image": "karwa-glass-02.webp",
      "price": 400
    },
    {
      "name": "Karwa Chauth Thali Display",
      "description": "A decorated thali displayed with matching festive vessels.",
      "image": "karwa-thali-display.webp",
      "price": null,
      "priceLabel": "Please enquire"
    },
    {
      "name": "Chalni and Karwa Thali",
      "description": "A festive thali with decorated karwa and chalni, photographed under moonlight.",
      "image": "karwa-moonlit-thali.webp",
      "price": null,
      "priceLabel": "Please enquire"
    },
    {
      "name": "Karwa and Lota Set",
      "description": "A coordinated decorated vessel set for festive use.",
      "image": "karwa-pot-set.webp",
      "price": null,
      "priceLabel": "Please enquire"
    }
  ],
  "wall-decor": [
    {
      "name": "Framed Aipan Pair",
      "description": "Two framed compositions featuring traditional geometric Aipan patterns.",
      "image": "wall-paintings-pair.webp",
      "price": 2000
    },
    {
      "name": "Traditional Framed Aipan",
      "description": "A framed red-and-white Aipan composition with a central medallion.",
      "image": "wall-art-original.webp",
      "price": 1500
    },
    {
      "name": "Lotus Mandala Wall Art",
      "description": "A framed lotus-centred composition with a deep red ground and dark wooden frame.",
      "image": "wall-art-lotus-edited.webp",
      "price": 1500
    }
  ],
  "fabric": [
    {
      "name": "Red Cloth Aipan Panel",
      "description": "A square textile panel with a central floral Aipan design.",
      "image": "cloth-work-01.webp",
      "price": 1200
    },
    {
      "name": "Auspicious Motif on Cloth",
      "description": "A red fabric piece featuring a white central motif and decorative border.",
      "image": "cloth-work-02.webp",
      "price": 1200
    },
    {
      "name": "Shri Motif Cloth Artwork",
      "description": "A decorative textile design with a yellow inner medallion and red foreground.",
      "image": "cloth-work-shri.webp",
      "price": 1200
    }
  ],
  "mdf-coasters": [
    {
      "name": "MDF Aipan Panel",
      "description": "A rectangular MDF decorative panel with a traditional Swastik-centred design.",
      "image": "mdf-panel-swastik.webp",
      "price": null,
      "priceLabel": "Please enquire"
    },
    {
      "name": "Round MDF Coaster Set",
      "description": "A set of four round MDF coasters with matching Aipan-inspired motifs.",
      "image": "mdf-coaster-set-01.webp",
      "price": 800
    },
    {
      "name": "Square MDF Coaster Set",
      "description": "A set of square red-and-white MDF coasters with geometric borders.",
      "image": "mdf-coaster-set-02.webp",
      "price": 800
    }
  ],
  "other-exclusivities": [
    {
      "name": "Mandala Artwork",
      "description": "A distinctive Mandala artwork. Mandala is presented here as a separate art form and is not classified as Kumaoni Aipan.",
      "image": "mandala-art.webp",
      "price": 1200
    }
  ]
};
// Admin-managed products are authoritative for any collection that has
// records in the Admin database. Other collections retain their original
// curated catalogue until products are added to them in Admin.
const adminProducts = window.AIPAN_ADMIN_PRODUCTS || {};
Object.keys(adminProducts).forEach(key => {
  if (Array.isArray(adminProducts[key]) && adminProducts[key].length) {
    catalogue[key] = adminProducts[key];
  }
});
function money(value){return new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:0}).format(value||0)}
function getCart(){try{return JSON.parse(localStorage.getItem('aipanCart')||'[]')}catch(e){return []}}
function saveCart(cart){localStorage.setItem('aipanCart',JSON.stringify(cart));updateCartCount()}
function updateCartCount(){const count=getCart().reduce((n,p)=>n+p.qty,0);document.querySelectorAll('[data-cart-count]').forEach(el=>el.textContent=count)}
function productCard(p,idx){const imageSource=p.imageUrl||`../images/artwork/${p.image}`;const priceText=p.priceLabel||(p.unit&&p.unit.toLowerCase()!=='each'?`${money(p.price)} / ${p.unit}`:money(p.price));return `<article class="product-card"><img src="${imageSource}" alt="${p.name}" loading="lazy" style="object-fit:contain;background:#fffaf2"><div class="card-copy"><h3>${p.name}</h3><p>${p.description}</p><div class="price">${priceText}</div><div class="quantity"><button type="button" aria-label="Decrease quantity" data-minus="${idx}">−</button><input aria-label="Quantity" type="number" min="1" value="1" data-qty="${idx}"><button type="button" aria-label="Increase quantity" data-plus="${idx}">+</button></div>${p.price==null?`<a class="button" href="../contact.html">Enquire</a>`:`<button class="button" type="button" data-add="${idx}">Add to cart</button>`}</div></article>`}
function renderCategory(){const key=document.body.dataset.category;if(!key)return;const list=catalogue[key]||[];const root=document.querySelector('#products');if(!root)return;root.innerHTML=list.map(productCard).join('');root.addEventListener('click',e=>{const plus=e.target.closest('[data-plus]'),minus=e.target.closest('[data-minus]'),add=e.target.closest('[data-add]');if(plus||minus){const idx=Number(plus?plus.dataset.plus:minus.dataset.minus);const input=root.querySelector(`[data-qty="${idx}"]`);input.value=Math.max(1,(Number(input.value)||1)+(plus?1:-1))}if(add){const idx=Number(add.dataset.add),p=list[idx],qty=Math.max(1,Number(root.querySelector(`[data-qty="${idx}"]`).value)||1),cart=getCart(),existing=cart.find(x=>x.name===p.name);if(existing)existing.qty+=qty;else cart.push({...p,qty});saveCart(cart);add.textContent='Added ✓';setTimeout(()=>add.textContent='Add to cart',1200)}})}
function renderCart(){const root=document.querySelector('#cart-items');if(!root)return;const cart=getCart();if(!cart.length){root.innerHTML='<p>Your cart is currently empty.</p>';document.querySelector('#cart-total').textContent='';return}root.innerHTML=cart.map((p,i)=>`<div class="cart-row"><div><strong>${p.name}</strong><br><small>${money(p.price)} each</small></div><div class="quantity"><button type="button" data-cart-minus="${i}">−</button><span>${p.qty}</span><button type="button" data-cart-plus="${i}">+</button></div><button class="button" type="button" data-remove="${i}">Remove</button></div>`).join('');document.querySelector('#cart-total').textContent=`Estimated total: ${money(cart.reduce((s,p)=>s+(p.price||0)*p.qty,0))}`;root.onclick=e=>{const b=e.target.closest('button');if(!b)return;const i=Number(b.dataset.cartMinus??b.dataset.cartPlus??b.dataset.remove);if(b.dataset.remove!==undefined)cart.splice(i,1);else if(b.dataset.cartMinus!==undefined)cart[i].qty=Math.max(1,cart[i].qty-1);else if(b.dataset.cartPlus!==undefined)cart[i].qty++;saveCart(cart);renderCart()}}
function applySiteConfig(){const cfg=window.AIPAN_CONFIG||{};document.querySelectorAll('[data-artist-name]').forEach(el=>el.textContent=cfg.artistName||'Mamta Tewari');const link=document.querySelector('[data-whatsapp-link]');if(link){if(cfg.whatsappNumber){link.href=`https://wa.me/${cfg.whatsappNumber}`;link.hidden=false}else link.hidden=true}}
document.addEventListener('DOMContentLoaded',()=>{updateCartCount();renderCategory();renderCart();applySiteConfig()});
