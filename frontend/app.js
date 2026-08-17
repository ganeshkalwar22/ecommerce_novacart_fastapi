const API = "";
const state = {
  products: [], allLoaded: false, page: 1, limit: 12, search: "", category: null, sort: "featured",
  cart: [], cartId: null, token: localStorage.getItem("novacart_access") || "",
  refresh: localStorage.getItem("novacart_refresh") || "", user: null, role: localStorage.getItem("novacart_role") || ""
};
const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];

function formatErrorMessage(error, fallback="Something went wrong") {
  if (error == null) return fallback;
  if (typeof error === "string") return error;
  if (error instanceof Error) return error.message || fallback;
  if (Array.isArray(error)) return error.map(x=>formatErrorMessage(x,"")).filter(Boolean).join(" | ") || fallback;
  if (typeof error === "object") {
    if (error.msg) return `${Array.isArray(error.loc) ? error.loc.filter(x=>!['body','query','path'].includes(x)).join('.') + ': ' : ''}${error.msg}`;
    if (error.detail !== undefined) return formatErrorMessage(error.detail,fallback);
    if (error.message !== undefined) return formatErrorMessage(error.message,fallback);
    try { return JSON.stringify(error); } catch { return fallback; }
  }
  return String(error);
}
function toast(message){ const el=$("#toast"); el.textContent=formatErrorMessage(message); el.classList.add("show"); clearTimeout(window.__toast); window.__toast=setTimeout(()=>el.classList.remove("show"),3600); }

async function api(path, options={}) {
  const headers = new Headers(options.headers || {});
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type","application/json");
  if (state.token) headers.set("Authorization",`Bearer ${state.token}`);
  let res = await fetch(API+path,{...options,headers});
  if(res.status===401 && state.refresh){
    try{
      const rr=await fetch(API+"/auth/refresh",{method:"POST",headers:{refresh_token:state.refresh}});
      if(rr.ok){const t=await rr.json();state.token=t.access_token;state.refresh=t.refresh_token;localStorage.setItem("novacart_access",state.token);localStorage.setItem("novacart_refresh",state.refresh);headers.set("Authorization",`Bearer ${state.token}`);res=await fetch(API+path,{...options,headers});}
    }catch{}
  }
  if(!res.ok){let detail=`Request failed (${res.status})`;try{detail=formatErrorMessage(await res.json(),detail)}catch{try{detail=(await res.text())||detail}catch{}}throw new Error(detail)}
  if(res.status===204)return null; return res.json();
}
function money(n){return `₹${Number(n||0).toLocaleString("en-IN",{maximumFractionDigits:0})}`}
function discounted(p){return Number(p?.price||0)*(1-Number(p?.discount_percentage||0)/100)}
function escapeHtml(v){return String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"}[c]))}
function safeUrl(v){try{const u=new URL(v,location.origin);return ["http:","https:"].includes(u.protocol)?u.href:"#"}catch{return "#"}}
function openModal(id){$("#"+id).classList.remove("hidden")}
function closeModal(id){$("#"+id).classList.add("hidden")}

async function loadCategories(){
  try{
    const r=await api("/categories/?page=1&limit=100"), cats=r.data||[];
    $("#categories").innerHTML=`<button class="chip active" data-cat="">All</button>`+cats.map(c=>`<button class="chip" data-cat="${c.id}" data-name="${escapeHtml(c.name)}">${escapeHtml(c.name)}</button>`).join("");
    $$("#categories .chip").forEach(b=>b.addEventListener("click",()=>{$$("#categories .chip").forEach(x=>x.classList.remove("active"));b.classList.add("active");state.category=b.dataset.name||null;renderProducts()}));
    populateCategorySelect(cats);
  }catch(e){$("#categories").innerHTML="";}
}
function populateCategorySelect(cats){$("#pCategory").innerHTML=cats.length?`<option value="">Select category</option>`+cats.map(c=>`<option value="${c.id}">${escapeHtml(c.name)}</option>`).join(""):`<option value="">No categories — create one</option>`}
async function loadProducts(reset=true){
  if(reset){state.page=1;state.products=[];state.allLoaded=false}
  const q=new URLSearchParams({page:state.page,limit:state.limit,search:state.search});
  try{const r=await api(`/products/?${q}`), incoming=r.data||[];state.products=reset?incoming:[...state.products,...incoming];state.allLoaded=incoming.length<state.limit;renderProducts()}catch(e){toast(e.message);renderProducts()}
}
function renderProducts(){
  let list=[...state.products];
  if(state.category)list=list.filter(p=>String(p.category?.name||"").toLowerCase()===state.category.toLowerCase());
  if(state.sort==="price-low")list.sort((a,b)=>discounted(a)-discounted(b));
  if(state.sort==="price-high")list.sort((a,b)=>discounted(b)-discounted(a));
  if(state.sort==="rating")list.sort((a,b)=>Number(b.rating)-Number(a.rating));
  $("#resultCount").textContent=`${list.length} product${list.length===1?"":"s"}`;$("#empty").classList.toggle("hidden",list.length!==0);$("#products").innerHTML=list.map(productCard).join("");$("#loadMore").classList.toggle("hidden",state.allLoaded||!state.products.length);
  $$("#products .add-btn").forEach(b=>b.addEventListener("click",()=>addToCart(Number(b.dataset.id))));
  $$("#products [data-view-product]").forEach(b=>b.addEventListener("click",()=>openReviews(Number(b.dataset.viewProduct))));
}
function productCard(p){
  const image=p.thumbnail||(p.images&&p.images[0]), d=Number(p.discount_percentage||0);
  return `<article class="product-card"><div class="product-image">${image?`<img src="${safeUrl(image)}" alt="${escapeHtml(p.title)}" loading="lazy" onerror="this.style.display='none';this.nextElementSibling.style.display='block'">`:''}<span class="placeholder" style="${image?'display:none':''}">✦</span>${d>0?`<span class="badge">${Math.round(d)}% OFF</span>`:""}</div><div class="product-info"><div class="brand-line">${escapeHtml(p.brand||"NovaCart")} ${p.seller_id?`<span>Independent seller</span>`:""}</div><div class="product-title">${escapeHtml(p.title)}</div><div class="rating">★ ${Number(p.rating||0).toFixed(1)} · ${p.stock>0?`${p.stock} in stock`:"Out of stock"}</div><div class="price-row"><div class="price">${money(discounted(p))}${d>0?`<span class="old-price">${money(p.price)}</span>`:""}</div></div><div class="product-actions"><button class="view-btn" data-view-product="${p.id}" type="button">Reviews</button><button class="add-btn" data-id="${p.id}" type="button" ${p.stock<=0?"disabled":""}>+</button></div></div></article>`;
}
function addToCart(id){const p=state.products.find(x=>x.id===id);if(!p)return;const existing=state.cart.find(x=>x.product_id===id);if(existing)existing.quantity=Math.min(existing.quantity+1,p.stock);else state.cart.push({product_id:id,quantity:1,product:p});renderCart();toast("Added to cart")}
function changeQty(id,delta){const item=state.cart.find(x=>x.product_id===id);if(!item)return;item.quantity+=delta;if(item.quantity<=0)state.cart=state.cart.filter(x=>x.product_id!==id);else item.quantity=Math.min(item.quantity,item.product?.stock||item.quantity);renderCart()}
function renderCart(){
  $("#cartCount").textContent=state.cart.reduce((n,x)=>n+x.quantity,0);
  if(!state.cart.length){$("#cartItems").innerHTML=`<div class="empty"><div>◌</div><h3>Your bag is empty</h3><p>Add something you like from the collection.</p></div>`;$("#cartTotal").textContent=money(0);return}
  $("#cartItems").innerHTML=state.cart.map(i=>`<div class="cart-item"><div class="cart-thumb">${i.product?.thumbnail?`<img src="${safeUrl(i.product.thumbnail)}" alt="">`:""}</div><div><h4>${escapeHtml(i.product?.title||`Product #${i.product_id}`)}</h4><small>${money(discounted(i.product))} each</small><div class="qty"><button data-q="${i.product_id}" data-d="-1">−</button><span>${i.quantity}</span><button data-q="${i.product_id}" data-d="1">+</button></div></div><strong>${money(discounted(i.product)*i.quantity)}</strong></div>`).join("");
  $$("#cartItems [data-q]").forEach(b=>b.addEventListener("click",()=>changeQty(Number(b.dataset.q),Number(b.dataset.d))));$("#cartTotal").textContent=money(state.cart.reduce((s,i)=>s+discounted(i.product)*i.quantity,0));
  updateCartActions();
}
function updateCartActions(){
  const buyer=state.role==="buyer";
  $("#saveCartBtn").disabled=!buyer;$("#placeOrderBtn").disabled=!buyer;$("#cartHint").textContent=buyer?"Save your cart, then place an order. Sellers will be notified automatically.":state.token?"Sellers manage products from Seller Center. Sign in as a buyer to place orders.":"Sign in as a buyer to save your cart and place an order.";
}
async function loadSavedCart(){if(!state.token||state.role!=="buyer")return;try{const r=await api("/carts/?page=1&limit=100"),carts=r.data||[],cart=carts[0];if(cart){state.cartId=cart.id;state.cart=cart.cart_items.map(i=>({product_id:i.product_id,quantity:i.quantity,product:i.product}))}renderCart()}catch{}}
async function saveCart(silent=false){
  if(!state.token){openModal("authModal");setAuthTab("login");toast("Sign in as a buyer to save your cart");return null}
  if(state.role!=="buyer"){toast("Only buyer accounts can place orders");return null}
  if(!state.cart.length){toast("Your cart is empty");return null}
  const payload={cart_items:state.cart.map(i=>({product_id:i.product_id,quantity:i.quantity}))};
  try{let r=state.cartId?await api(`/carts/${state.cartId}`,{method:"PUT",body:JSON.stringify(payload)}):await api("/carts/",{method:"POST",body:JSON.stringify(payload)});state.cartId=r.data.id;if(!silent)toast("Cart saved");return state.cartId}catch(e){toast(e.message);return null}
}
async function placeOrder(){
  if(state.role!=="buyer"){toast("Sign in as a buyer to place an order");openModal("authModal");return}
  if(!state.cart.length){toast("Your cart is empty");return}
  const cartId=await saveCart(true);if(!cartId)return;
  if(!confirm("Place this order? The relevant seller(s) will receive an email."))return;
  try{const r=await api(`/orders/from-cart/${cartId}`,{method:"POST"});state.cart=[];state.cartId=null;renderCart();closeCart();toast(`Order #${r.id} placed successfully`);await loadProducts(true);await loadBuyerOrders()}catch(e){toast(e.message)}
}

async function showAccount(){
  if(!state.token){openModal("authModal");return}
  try{const r=await api("/me/"),u=r.data;state.user=u;state.role=u.role;localStorage.setItem("novacart_role",state.role);updateRoleUI();$("#accountBody").innerHTML=`<div class="profile-card"><div class="avatar">${escapeHtml(u.full_name.charAt(0).toUpperCase())}</div><div><strong>${escapeHtml(u.full_name)}</strong><span>@${escapeHtml(u.username)}</span></div></div><div class="account-row"><span>Email</span><strong>${escapeHtml(u.email)}</strong></div><div class="account-row"><span>Account type</span><strong class="role-pill">${escapeHtml(u.role)}</strong></div><div class="account-actions"><button id="logoutBtn" class="secondary-btn">Sign out</button><button class="primary-btn" data-close="accountModal">Done</button></div>`;openModal("accountModal");$("#logoutBtn").addEventListener("click",logout)}catch{logout();toast("Session expired — please sign in again")}
}
function logout(){state.token="";state.refresh="";state.role="";state.user=null;state.cart=[];state.cartId=null;localStorage.removeItem("novacart_access");localStorage.removeItem("novacart_refresh");localStorage.removeItem("novacart_role");updateRoleUI();closeModal("accountModal");closeModal("authModal");closeModal("sellerModal");closeModal("ordersModal");renderCart();toast("Signed out")}
async function login(e){e.preventDefault();setAuthMessage("");const fd=new URLSearchParams();fd.set("username",$("#loginUsername").value);fd.set("password",$("#loginPassword").value);try{const r=await fetch(API+"/auth/login",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body:fd});if(!r.ok){let err={};try{err=await r.json()}catch{}throw new Error(formatErrorMessage(err,"Invalid credentials"))}const t=await r.json();state.token=t.access_token;state.refresh=t.refresh_token;state.role=t.role || "buyer";
localStorage.setItem("novacart_access",state.token);localStorage.setItem("novacart_refresh",state.refresh);localStorage.setItem("novacart_role",state.role);updateRoleUI();closeModal("authModal");await loadSavedCart();toast(state.role==="seller"?"Welcome to your Seller Center":"Welcome back")}catch(e){setAuthMessage(formatErrorMessage(e,"Login failed"))}}
async function signup(e){
  e.preventDefault();
  setAuthMessage("");

  const selected = document.querySelector('input[name="signupRole"]:checked');

  // Public signup allows ONLY buyer and seller.
  // Admin accounts must be created/managed directly in the database.
  if (!selected || !["buyer", "seller"].includes(selected.value)) {
    setAuthMessage("Please select either Buyer or Seller.");
    return;
  }

  const payload = {
    full_name: $("#signupName").value.trim(),
    username: $("#signupUsername").value.trim(),
    email: $("#signupEmail").value.trim(),
    password: $("#signupPassword").value,
    role: selected.value
  };

  if (!payload.full_name || !payload.username || !payload.email || !payload.password) {
    setAuthMessage("Please fill in all required fields.");
    return;
  }

  try {
    await api("/auth/signup", {
      method: "POST",
      body: JSON.stringify(payload)
    });

    setAuthTab("login");
    $("#loginUsername").value = payload.username;

    toast(
      payload.role === "seller"
        ? "Seller account created — check your email for a welcome message."
        : "Buyer account created — check your email for a welcome message."
    );
  } catch (e) {
    setAuthMessage(
      formatErrorMessage(e, "Could not create account")
    );
  }
}
function setAuthTab(tab){$$('[data-auth-tab]').forEach(b=>b.classList.toggle("active",b.dataset.authTab===tab));$("#loginForm").classList.toggle("hidden",tab!=="login");$("#signupForm").classList.toggle("hidden",tab!=="signup");$("#forgotForm").classList.add("hidden");$("#resetForm").classList.add("hidden");$("#authTitle").textContent=tab==="login"?"Sign in to NovaCart":"Create your NovaCart account";$("#authSubtitle").textContent=tab==="login"?"Shop, sell and manage your marketplace account.":"Choose buyer or seller — you can start immediately.";setAuthMessage("")}
function setAuthMessage(x){$("#authMessage").textContent=x||""}

function enforcePublicRoles(){
  // Remove any accidentally leftover admin option from the signup UI.
  $$('input[name="signupRole"]').forEach(input => {
    if (input.value !== "buyer" && input.value !== "seller") {
      const wrapper = input.closest(".role-option") || input.parentElement;
      if (wrapper) wrapper.remove();
      else input.remove();
    }
  });
}
function openCart(){$("#cartDrawer").classList.add("open");$("#cartDrawer").setAttribute("aria-hidden","false");$("#drawerBackdrop").classList.remove("hidden");updateCartActions()}
function closeCart(){$("#cartDrawer").classList.remove("open");$("#cartDrawer").setAttribute("aria-hidden","true");$("#drawerBackdrop").classList.add("hidden")}

function updateRoleUI(){
  const seller = state.role === "seller";
  const buyer = state.role === "buyer";

  // Public website has only Buyer and Seller experiences.
  // There is intentionally no Admin signup/login UI.
  $("#sellerBtn").classList.toggle("hidden", !seller);
  $("#ordersBtn").classList.toggle("hidden", !buyer);

  // Hide any legacy admin controls if they still exist in index.html.
  const legacyAdminSelectors = [
    "#adminBtn",
    "#adminModal",
    "[data-admin-tab]",
    "#adminProducts",
    "#adminCategories",
    "#adminUsers"
  ];

  legacyAdminSelectors.forEach(selector => {
    $$(selector).forEach(el => {
      if (el.matches && el.matches("button, a")) {
        el.classList.add("hidden");
      } else if (el.id) {
        el.classList.add("hidden");
      }
    });
  });

  updateCartActions();
}
async function openSeller(){
  if(state.role!=="seller"){
    openModal("authModal");
    setAuthTab("signup");

    const input = document.querySelector(
      'input[name="signupRole"][value="seller"]'
    );

    if(input){
      input.checked = true;
      $$(".role-option").forEach(
        x => x.classList.remove("selected")
      );
      input.closest(".role-option")?.classList.add("selected");
    }

    toast("Create a seller account to start listing products");
    return;
  }
  try{
    const r=await api("/me/");
    state.user=r.data;
    state.role=r.data.role;
    localStorage.setItem("novacart_role",state.role);
    openModal("sellerModal");
    await refreshSeller();
  }catch(e){toast(e.message)}
}
async function refreshSeller(){await Promise.all([loadSellerStats(),loadSellerProducts(),loadCategories(),loadSellerOrders()])}
async function loadSellerStats(){try{const r=await api("/seller/stats");const s=r;$("#statProducts").textContent=s.products;$("#statActiveProducts").textContent=`${s.active_products} active`;$("#statOrders").textContent=s.orders;$("#statPendingOrders").textContent=`${s.pending_orders} pending`;$("#statRevenue").textContent=money(s.revenue);$("#statRating").textContent=Number(s.average_rating||0).toFixed(1)+" ★"}catch(e){toast(formatErrorMessage(e,"Could not load seller stats"))}}
function sellerTab(tab){$$('[data-seller-tab]').forEach(b=>b.classList.toggle("active",b.dataset.sellerTab===tab));$("#sellerProducts").classList.toggle("hidden",tab!=="products");$("#sellerOrders").classList.toggle("hidden",tab!=="orders");if(tab==="orders")loadSellerOrders()}
async function loadSellerProducts(){try{const r=await api("/products/mine"),list=r.data||[];$("#sellerProductList").innerHTML=list.map(p=>`<div class="dashboard-item"><div class="dashboard-main"><strong>${escapeHtml(p.title)}</strong><span>${money(discounted(p))} · stock ${p.stock} · ${escapeHtml(p.category?.name||"")}</span></div><div class="item-actions"><button class="tiny-btn" data-edit-product="${p.id}">Edit</button><button class="tiny-btn danger-btn" data-delete-product="${p.id}">Delete</button></div></div>`).join("")||`<div class="empty small"><h3>No products yet</h3><p>Add your first product and start selling.</p></div>`;$$('[data-edit-product]').forEach(b=>b.addEventListener('click',()=>editProduct(Number(b.dataset.editProduct))));$$('[data-delete-product]').forEach(b=>b.addEventListener('click',()=>deleteProduct(Number(b.dataset.deleteProduct))))}catch(e){toast(e.message)}}
async function loadSellerOrders(){try{const r=await api("/orders/seller"),orders=r.data||[];$("#sellerOrderList").innerHTML=orders.map(order=>sellerOrderCard(order)).join("")||`<div class="empty small"><h3>No orders yet</h3><p>New customer orders will appear here.</p></div>`;$$('[data-status-order]').forEach(b=>b.addEventListener('click',()=>changeOrderStatus(Number(b.dataset.statusOrder),b.dataset.status)))}catch(e){toast(e.message)}}
function sellerOrderCard(o){return `<div class="order-card"><div class="order-head"><div><strong>Order #${o.id}</strong><span>${new Date(o.created_at).toLocaleString()}</span></div><span class="status ${o.status}">${o.status}</span></div><div class="order-buyer">Buyer: <strong>${escapeHtml(o.buyer?.full_name||"Customer")}</strong></div><div class="order-lines">${o.items.filter(i=>i.seller_id===state.user?.id).map(i=>`<div><span>${escapeHtml(i.product_title)} × ${i.quantity}</span><strong>${money(i.subtotal)}</strong></div>`).join("")}</div><div class="order-foot"><strong>${money(o.items.filter(i=>i.seller_id===state.user?.id).reduce((s,i)=>s+i.subtotal,0))}</strong><div>${o.status==='pending'?`<button class="tiny-btn" data-status-order="${o.id}" data-status="accepted">Accept</button><button class="tiny-btn danger-btn" data-status-order="${o.id}" data-status="rejected">Reject</button>`:""}</div></div></div>`}
async function changeOrderStatus(id,status){try{await api(`/orders/${id}/status`,{method:"PATCH",body:JSON.stringify({status})});toast(`Order #${id} marked ${status}`);await loadSellerOrders()}catch(e){toast(e.message)}}
function resetImageUI(){
  const fileInput = $("#pImageFile");
  const previewWrap = $("#imagePreviewWrap");
  const preview = $("#imagePreview");
  const status = $("#imageUploadStatus");

  if(fileInput) fileInput.value = "";
  if(preview) preview.removeAttribute("src");
  if(previewWrap) previewWrap.classList.add("hidden");
  if(status) status.textContent = "";
}

function showImagePreview(src){
  const previewWrap = $("#imagePreviewWrap");
  const preview = $("#imagePreview");
  if(!previewWrap || !preview) return;

  preview.src = src;
  previewWrap.classList.remove("hidden");
}

async function uploadProductImage(){
  const input = $("#pImageFile");
  const status = $("#imageUploadStatus");

  if(!input || !input.files || !input.files.length){
    throw new Error("Please choose a product image.");
  }

  const file = input.files[0];

  const allowed = [
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif"
  ];

  if(!allowed.includes(file.type)){
    throw new Error("Please choose a JPG, PNG, WEBP or GIF image.");
  }

  // Keep uploads reasonably small for the local marketplace.
  if(file.size > 5 * 1024 * 1024){
    throw new Error("Image must be smaller than 5 MB.");
  }

  const form = new FormData();
  form.append("file", file);

  if(status) status.textContent = "Uploading image...";

  try{
    const result = await api("/products/upload-image", {
      method: "POST",
      body: form
    });

    const url = result.url || result.image_url;

    if(!url){
      throw new Error("Image uploaded but the server did not return an image URL.");
    }

    if(status) status.textContent = "Image uploaded successfully.";
    showImagePreview(url);

    return url;
  }catch(error){
    if(status) status.textContent = "";
    throw error;
  }
}

function clearProductForm(){
  $("#productId").value="";
  $("#pTitle").value="";
  $("#pBrand").value="";
  $("#pPrice").value="";
  $("#pDiscount").value=0;
  $("#pRating").value=4.5;
  $("#pStock").value=10;
  $("#pDescription").value="";
  $("#pCategory").value="";
  resetImageUI();
  $("#productForm").classList.remove("hidden");
}

async function editProduct(id){
  try{
    const r=await api(`/products/${id}`);
    const p=r.data;

    $("#productId").value=p.id;
    $("#pTitle").value=p.title;
    $("#pBrand").value=p.brand;
    $("#pPrice").value=p.price;
    $("#pDiscount").value=p.discount_percentage;
    $("#pRating").value=p.rating;
    $("#pStock").value=p.stock;
    $("#pCategory").value=p.category_id;
    $("#pDescription").value=p.description;

    resetImageUI();

    const existingImage =
      p.thumbnail ||
      (Array.isArray(p.images) ? p.images[0] : "");

    if(existingImage){
      showImagePreview(safeUrl(existingImage));
      const status = $("#imageUploadStatus");
      if(status) status.textContent = "Current product image";
    }

    $("#productForm").classList.remove("hidden");
  }catch(e){
    toast(formatErrorMessage(e, "Could not load product"));
  }
}

async function deleteProduct(id){
  if(!confirm("Delete this product?")) return;

  try{
    await api(`/products/${id}`, {method:"DELETE"});
    toast("Product deleted");
    await loadSellerProducts();
    await loadProducts(true);
  }catch(e){
    toast(formatErrorMessage(e, "Could not delete product"));
  }
}

$("#productForm").addEventListener("submit", async e=>{
  e.preventDefault();

  const id=$("#productId").value;
  const categoryId=$("#pCategory").value;

  if(!categoryId){
    toast("Please select a category");
    return;
  }

  const title=$("#pTitle").value.trim();
  const brand=$("#pBrand").value.trim();
  const description=$("#pDescription").value.trim();
  const price=Number($("#pPrice").value);
  const discount=Number($("#pDiscount").value);
  const rating=Number($("#pRating").value);
  const stock=Number($("#pStock").value);

  if(!title){ toast("Product title is required."); return; }
  if(!brand){ toast("Brand is required."); return; }
  if(!description){ toast("Description is required."); return; }
  if(!Number.isFinite(price) || price < 0){ toast("Enter a valid product price."); return; }
  if(!Number.isFinite(discount) || discount < 0 || discount > 100){
    toast("Discount must be between 0 and 100.");
    return;
  }
  if(!Number.isFinite(rating) || rating < 0 || rating > 5){
    toast("Rating must be between 0 and 5.");
    return;
  }
  if(!Number.isInteger(stock) || stock < 0){
    toast("Stock must be a whole number greater than or equal to 0.");
    return;
  }

  try{
    /*
      New product:
        upload image -> receive URL -> create product

      Existing product:
        if seller chooses a new image, upload it first.
        otherwise keep the current image.
    */
    let imageUrl = "";

    const input = $("#pImageFile");
    const hasNewImage = input && input.files && input.files.length > 0;

    if(hasNewImage){
      imageUrl = await uploadProductImage();
    }else{
      const preview = $("#imagePreview");
      imageUrl = preview?.getAttribute("src") || "";
    }

    if(!imageUrl){
      toast("Please choose a product image.");
      return;
    }

    const payload={
      title,
      description,
      price,
      discount_percentage:discount,
      rating,
      stock,
      brand,

      // Same uploaded image is used for both.
      thumbnail:imageUrl,
      images:[imageUrl],

      is_published:true,
      category_id:Number(categoryId)
    };

    if(id){
      await api(`/products/${id}`, {
        method:"PUT",
        body:JSON.stringify(payload)
      });
    }else{
      await api("/products/", {
        method:"POST",
        body:JSON.stringify(payload)
      });
    }

    $("#productForm").classList.add("hidden");

    toast(id ? "Product updated successfully" : "Product published successfully");

    await loadSellerProducts();
    await loadProducts(true);

  }catch(e){
    console.error("Product save failed:", e);
    toast(formatErrorMessage(e, "Could not save product."));
  }
});

$("#pImageFile")?.addEventListener("change", e=>{
  const file=e.target.files?.[0];
  if(!file) return;

  const allowed=["image/jpeg","image/png","image/webp","image/gif"];

  if(!allowed.includes(file.type)){
    toast("Please choose a JPG, PNG, WEBP or GIF image.");
    e.target.value="";
    return;
  }

  if(file.size > 5 * 1024 * 1024){
    toast("Image must be smaller than 5 MB.");
    e.target.value="";
    return;
  }

  const reader=new FileReader();

  reader.onload=()=>{
    showImagePreview(reader.result);
    const status=$("#imageUploadStatus");
    if(status) status.textContent="Ready to upload.";
  };

  reader.readAsDataURL(file);
});

$("#removeImageBtn")?.addEventListener("click", ()=>{
  resetImageUI();
});

async function requestPasswordReset(e){
  e.preventDefault();
  setAuthMessage("");
  try{
    await api("/auth/forgot-password",{method:"POST",body:JSON.stringify({email:$("#forgotEmail").value.trim()})});
    $("#forgotEmail").value="";
    setAuthMessage("If that email is registered, a reset link has been sent. Check your inbox.");
  }catch(err){setAuthMessage(formatErrorMessage(err,"Could not request a reset"));}
}
async function submitPasswordReset(e){
  e.preventDefault();
  const token=new URLSearchParams(location.search).get("reset_token");
  const password=$("#resetPassword").value;
  const confirm=$("#resetPasswordConfirm").value;
  if(!token){setAuthMessage("This reset link is missing its token.");return}
  if(password!==confirm){setAuthMessage("Passwords do not match.");return}
  try{
    await api("/auth/reset-password",{method:"POST",body:JSON.stringify({token,new_password:password})});
    history.replaceState({},"",location.pathname);
    $("#resetPassword").value="";$("#resetPasswordConfirm").value="";
    setAuthTab("login");setAuthMessage("Password reset successfully. Sign in with your new password.");
  }catch(err){setAuthMessage(formatErrorMessage(err,"Reset link is invalid or expired."));}
}
function openForgot(){
  openModal("authModal");
  $("#loginForm").classList.add("hidden");$("#signupForm").classList.add("hidden");$("#forgotForm").classList.remove("hidden");$("#resetForm").classList.add("hidden");
  $$("[data-auth-tab]").forEach(b=>b.classList.remove("active"));$("#authTitle").textContent="Forgot your password?";$("#authSubtitle").textContent="We'll email you a secure link that expires in 30 minutes.";setAuthMessage("");
}
function openResetFromUrl(){
  const token=new URLSearchParams(location.search).get("reset_token");
  if(!token)return;
  openModal("authModal");$("#loginForm").classList.add("hidden");$("#signupForm").classList.add("hidden");$("#forgotForm").classList.add("hidden");$("#resetForm").classList.remove("hidden");$$("[data-auth-tab]").forEach(b=>b.classList.remove("active"));$("#authTitle").textContent="Create a new password";$("#authSubtitle").textContent="Choose a strong password for your NovaCart account.";setAuthMessage("");
}
let reviewProductId=null, selectedReviewRating=0;
function reviewStars(r){return "★".repeat(Math.round(r))+"☆".repeat(5-Math.round(r))}
async function openReviews(productId){
  reviewProductId=productId;selectedReviewRating=0;openModal("reviewModal");$("#reviewForm").classList.add("hidden");$("#reviewHint").textContent="Loading reviews…";
  try{
    const [productResult,reviews]=await Promise.all([api(`/products/${productId}`),api(`/products/${productId}/reviews`)]);
    const p=productResult.data;$("#reviewProductTitle").textContent=p.title;$("#reviewAverage").textContent=Number(reviews.average_rating||0).toFixed(1);$("#reviewStars").textContent=reviewStars(reviews.average_rating||0);$("#reviewCount").textContent=`${reviews.total_reviews||0} review${reviews.total_reviews===1?"":"s"}`;
    $("#reviewList").innerHTML=(reviews.data||[]).map(r=>`<article class="review-item"><div class="review-item-head"><strong>${escapeHtml(r.buyer_name||"Buyer")} · ${reviewStars(r.rating)}</strong><span>${new Date(r.created_at).toLocaleDateString()}</span></div><p>${escapeHtml(r.comment)}</p></article>`).join("")||`<div class="empty small"><h3>No reviews yet</h3><p>Be the first verified buyer to review this product.</p></div>`;
    if(state.role==="buyer"){$("#reviewForm").classList.remove("hidden");$("#reviewHint").textContent="Only buyers who have ordered this product can review it."}else{$("#reviewHint").textContent=state.token?"Sign in as a buyer to leave a review.":"Sign in as a buyer after purchasing to leave a review."}
  }catch(e){toast(formatErrorMessage(e,"Could not load reviews"));}
}
async function loadBuyerOrders(){if(state.role!=="buyer")return;try{const r=await api("/orders/mine"),orders=r.data||[];$("#buyerOrderList").innerHTML=orders.map(o=>`<div class="order-card"><div class="order-head"><div><strong>Order #${o.id}</strong><span>${new Date(o.created_at).toLocaleString()}</span></div><span class="status ${o.status}">${o.status}</span></div><div class="order-lines">${o.items.map(i=>`<div><span>${escapeHtml(i.product_title)} × ${i.quantity}</span><strong>${money(i.subtotal)}</strong></div>`).join("")}</div><div class="order-foot"><strong>Total ${money(o.total_amount)}</strong></div></div>`).join("")||`<div class="empty small"><h3>No orders yet</h3><p>Your placed orders will appear here.</p></div>`}catch(e){toast(e.message)}}
async function openOrders(){if(state.role!=="buyer"){toast("Buyer account required");return}await loadBuyerOrders();openModal("ordersModal")}

$("#forgotPasswordBtn").addEventListener("click",openForgot);$("#backToLoginBtn").addEventListener("click",()=>setAuthTab("login"));$("#forgotForm").addEventListener("submit",requestPasswordReset);$("#resetForm").addEventListener("submit",submitPasswordReset);$("#starPicker").querySelectorAll("button").forEach(b=>b.addEventListener("click",()=>{selectedReviewRating=Number(b.dataset.rating);$("#starPicker").querySelectorAll("button").forEach(x=>x.classList.toggle("active",Number(x.dataset.rating)<=selectedReviewRating));}));$("#reviewForm").addEventListener("submit",async e=>{e.preventDefault();if(!state.token){openModal("authModal");setAuthTab("login");return}if(!selectedReviewRating){toast("Choose a rating first");return}try{await api(`/products/${reviewProductId}/reviews`,{method:"POST",body:JSON.stringify({rating:selectedReviewRating,comment:$("#reviewComment").value.trim()})});$("#reviewComment").value="";toast("Review published");await openReviews(reviewProductId);await loadProducts(true)}catch(err){toast(formatErrorMessage(err,"Could not publish review"));}});$("#sellerBtn").addEventListener("click",openSeller);$("#sellHero").addEventListener("click",openSeller);$("#ordersBtn").addEventListener("click",openOrders);$("#accountBtn").addEventListener("click",showAccount);$("#cartBtn").addEventListener("click",openCart);$("#drawerBackdrop").addEventListener("click",closeCart);$("#saveCartBtn").addEventListener("click",()=>saveCart(false));$("#placeOrderBtn").addEventListener("click",placeOrder);
$("#newProductBtn").addEventListener("click",clearProductForm);$("#cancelProductBtn").addEventListener("click",()=>$("#productForm").classList.add("hidden"));$("#refreshSellerOrders").addEventListener("click",loadSellerOrders);
$$('[data-seller-tab]').forEach(b=>b.addEventListener('click',()=>sellerTab(b.dataset.sellerTab)));$$('[data-auth-tab]').forEach(b=>b.addEventListener('click',()=>setAuthTab(b.dataset.authTab)));$("#loginForm").addEventListener("submit",login);$("#signupForm").addEventListener("submit",signup);
$$('.role-option input').forEach(i=>i.addEventListener('change',()=>{$$('.role-option').forEach(x=>x.classList.remove('selected'));i.closest('.role-option').classList.add('selected')}));
$$('[data-close]').forEach(b=>b.addEventListener('click',()=>{const id=b.dataset.close;if(id==='cartDrawer')closeCart();else closeModal(id)}));
$("#search").addEventListener("input",e=>{state.search=e.target.value.trim();clearTimeout(window.__search);window.__search=setTimeout(()=>loadProducts(true),300)});$("#sort").addEventListener("change",e=>{state.sort=e.target.value;renderProducts()});$("#loadMore").addEventListener("click",()=>{state.page++;loadProducts(false)});$("#shopNow").addEventListener("click",()=>$("#catalog").scrollIntoView({behavior:"smooth"}));
document.addEventListener("keydown",e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();$("#search").focus()}if(e.key==='Escape'){closeCart();["authModal","sellerModal","ordersModal","accountModal"].forEach(closeModal)}});
enforcePublicRoles();
updateRoleUI();
openResetFromUrl();
(async()=>{await Promise.all([loadCategories(),loadProducts(true)]);await loadSavedCart();if(state.role==='buyer')await loadBuyerOrders()})();
