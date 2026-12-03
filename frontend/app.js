// Detecta automáticamente si el Front End corre desde Django (local o Alwaysdata) o standalone (Live Server / archivo local)
const API_BASE =
  window.location.origin.startsWith('http') && !['5500', '5501'].includes(window.location.port)
    ? `${window.location.origin}/api`
    : 'http://127.0.0.1:8000/api';

const TOKEN_STORAGE_KEY = 'inventario_jwt_access';
const REFRESH_STORAGE_KEY = 'inventario_jwt_refresh';

const state = {
  productos: [],
  categorias: [],
  accessToken: localStorage.getItem(TOKEN_STORAGE_KEY) || '',
  refreshToken: localStorage.getItem(REFRESH_STORAGE_KEY) || '',
  usuario: null,
};

// Referencias DOM
const el = {
  tbody: document.getElementById('products-tbody'),
  searchInput: document.getElementById('search-input'),
  categoryFilter: document.getElementById('category-filter'),
  btnRefresh: document.getElementById('btn-refresh'),
  btnNewProduct: document.getElementById('btn-new-product'),

  statTotal: document.getElementById('stat-total'),
  statStock: document.getElementById('stat-stock'),
  statValor: document.getElementById('stat-valor'),
  statActivos: document.getElementById('stat-activos'),

  httpMethod: document.getElementById('http-method'),
  httpUrl: document.getElementById('http-url'),
  httpStatus: document.getElementById('http-status'),

  authBanner: document.getElementById('auth-banner'),
  authBannerTitle: document.getElementById('auth-banner-title'),
  authBannerText: document.getElementById('auth-banner-text'),
  btnBannerLogin: document.getElementById('btn-banner-login'),

  productModal: document.getElementById('product-modal'),
  modalTitle: document.getElementById('modal-title'),
  productForm: document.getElementById('product-form'),
  productId: document.getElementById('product-id'),
  fieldCodigo: document.getElementById('field-codigo'),
  fieldCategoria: document.getElementById('field-categoria'),
  fieldNombre: document.getElementById('field-nombre'),
  fieldDescripcion: document.getElementById('field-descripcion'),
  fieldPrecio: document.getElementById('field-precio'),
  fieldStock: document.getElementById('field-stock'),
  fieldActivo: document.getElementById('field-activo'),
  productFormError: document.getElementById('product-form-error'),
  btnCloseProductModal: document.getElementById('btn-close-product-modal'),
  btnCancelProduct: document.getElementById('btn-cancel-product'),
  btnSubmitProduct: document.getElementById('btn-submit-product'),

  btnJwtModal: document.getElementById('btn-jwt-modal'),
  jwtDot: document.getElementById('jwt-dot'),
  jwtLabel: document.getElementById('jwt-label'),
  jwtModal: document.getElementById('jwt-modal'),
  btnCloseJwtModal: document.getElementById('btn-close-jwt-modal'),
  btnCancelJwt: document.getElementById('btn-cancel-jwt'),
  jwtForm: document.getElementById('jwt-form'),
  jwtUsername: document.getElementById('jwt-username'),
  jwtPassword: document.getElementById('jwt-password'),
  jwtFormError: document.getElementById('jwt-form-error'),
  jwtActivePanel: document.getElementById('jwt-active-panel'),
  jwtUserName: document.getElementById('jwt-user-name'),
  jwtUserRole: document.getElementById('jwt-user-role'),
  jwtUserGroups: document.getElementById('jwt-user-groups'),
  jwtTokenPreview: document.getElementById('jwt-token-preview'),
  btnCopyToken: document.getElementById('btn-copy-token'),
  btnLogoutJwt: document.getElementById('btn-logout-jwt'),

  toastContainer: document.getElementById('toast-container'),
};

function formatCLP(value) {
  const num = Number(value) || 0;
  return new Intl.NumberFormat('es-CL', {
    style: 'currency',
    currency: 'CLP',
    maximumFractionDigits: 0,
  }).format(num);
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text ?? '';
  return div.innerHTML;
}

function showToast(message, type = 'info') {
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  el.toastContainer.appendChild(toast);
  setTimeout(() => toast.remove(), 3500);
}

function updateHttpMonitor(method, path, status, statusText) {
  const m = method.toUpperCase();
  el.httpMethod.textContent = m;
  el.httpMethod.className = `method-badge method-${m.toLowerCase()}`;
  el.httpUrl.textContent = `/api${path}`;
  el.httpStatus.textContent = `${status} ${statusText || ''}`.trim();
  el.httpStatus.className = `status-pill ${status >= 200 && status < 300 ? 'status-ok' : 'status-err'}`;
}

function showAuthBanner(status, detail) {
  el.authBanner.classList.remove('hidden');
  if (status === 401) {
    el.authBannerTitle.textContent = 'HTTP 401 — Autenticación JWT requerida';
    el.authBannerText.textContent =
      detail || 'La API protegió este endpoint con IsAuthenticated. Inicia sesión para enviar el token Bearer.';
  } else {
    el.authBannerTitle.textContent = 'HTTP 403 — Permisos insuficientes';
    el.authBannerText.textContent =
      detail || 'El usuario actual pertenece a un grupo sin permisos para realizar esta acción.';
  }
}

function hideAuthBanner() {
  el.authBanner.classList.add('hidden');
}

function getCookie(name) {
  const match = document.cookie.match(new RegExp(`(^|;\\s*)${name}=([^;]*)`));
  return match ? decodeURIComponent(match[2]) : '';
}

async function apiRequest(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const headers = {
    Accept: 'application/json',
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(options.headers || {}),
  };

  if (state.accessToken && !options.skipAuth) {
    headers.Authorization = `Bearer ${state.accessToken}`;
  } else if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const csrfToken = getCookie('csrftoken');
    if (csrfToken) headers['X-CSRFToken'] = csrfToken;
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      method,
      headers,
    });
  } catch (err) {
    updateHttpMonitor(method, path, 'ERR', 'Sin conexión');
    throw new Error('No se pudo conectar con el servidor Django en http://127.0.0.1:8000.');
  }

  let data = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    data = await response.json();
  }

  updateHttpMonitor(method, path, response.status, response.statusText);

  if (response.status === 401 || response.status === 403) {
    showAuthBanner(response.status, data?.detail || data?.error);
  } else if (response.ok) {
    hideAuthBanner();
  }

  return { ok: response.ok, status: response.status, data };
}

function formatApiErrors(data) {
  if (!data) return 'Error desconocido en la API.';
  if (typeof data === 'string') return data;
  if (data.detail) return data.detail;
  if (data.error) return data.error;
  return Object.entries(data)
    .map(([field, msgs]) => `${field}: ${Array.isArray(msgs) ? msgs.join(', ') : msgs}`)
    .join(' | ');
}

// ============================================================================
// CONSUMO DE API: CATEGORÍAS (GET) Y PRODUCTOS (GET, POST, PUT, PATCH, DELETE)
// ============================================================================

async function cargarCategorias() {
  try {
    const res = await apiRequest('/categorias/');
    if (!res.ok) return;
    state.categorias = res.data || [];

    const filtroActual = el.categoryFilter.value;
    el.categoryFilter.innerHTML = '<option value="">Todas las categorías</option>';
    el.fieldCategoria.innerHTML = '<option value="">Sin categoría</option>';

    for (const cat of state.categorias) {
      const opt1 = new Option(cat.nombre, cat.id);
      const opt2 = new Option(cat.nombre, cat.id);
      el.categoryFilter.add(opt1);
      el.fieldCategoria.add(opt2);
    }
    el.categoryFilter.value = filtroActual;
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function cargarProductos() {
  const params = new URLSearchParams();
  const q = el.searchInput.value.trim();
  const cat = el.categoryFilter.value;
  if (q) params.set('search', q);
  if (cat) params.set('categoria', cat);
  const query = params.toString() ? `?${params.toString()}` : '';

  try {
    const res = await apiRequest(`/productos/${query}`);
    if (!res.ok) {
      state.productos = [];
      renderTabla();
      renderStats();
      showToast(formatApiErrors(res.data), 'error');
      return;
    }

    state.productos = res.data || [];
    renderTabla();
    renderStats();
  } catch (err) {
    el.tbody.innerHTML = `<tr><td colspan="7" class="empty-cell">${escapeHtml(err.message)}</td></tr>`;
    showToast(err.message, 'error');
  }
}

function renderStats() {
  const total = state.productos.length;
  const stock = state.productos.reduce((acc, p) => acc + Number(p.stock || 0), 0);
  const valor = state.productos.reduce((acc, p) => acc + Number(p.precio || 0) * Number(p.stock || 0), 0);
  const activos = state.productos.filter((p) => p.activo).length;

  el.statTotal.textContent = total;
  el.statStock.textContent = stock;
  el.statValor.textContent = formatCLP(valor);
  el.statActivos.textContent = activos;
}

function renderTabla() {
  if (!state.productos.length) {
    el.tbody.innerHTML = '<tr><td colspan="7" class="empty-cell">No hay productos para mostrar.</td></tr>';
    return;
  }

  el.tbody.innerHTML = state.productos
    .map((p) => {
      const stockClass = Number(p.stock) <= 5 ? 'stock-num stock-low' : 'stock-num';
      const catBadge = p.categoria_nombre
        ? `<span class="badge badge-cat">${escapeHtml(p.categoria_nombre)}</span>`
        : '<span class="badge badge-inactive">Sin categoría</span>';
      const estadoBadge = p.activo
        ? '<span class="badge badge-active">Activo</span>'
        : '<span class="badge badge-inactive">Inactivo</span>';

      return `
        <tr>
          <td><span class="sku-code">${escapeHtml(p.codigo)}</span></td>
          <td>
            <div class="product-name">${escapeHtml(p.nombre)}</div>
            ${p.descripcion ? `<div class="product-desc">${escapeHtml(p.descripcion)}</div>` : ''}
          </td>
          <td>${catBadge}</td>
          <td class="text-right"><strong>${formatCLP(p.precio)}</strong></td>
          <td class="text-center">
            <div class="stock-controls">
              <button type="button" class="stock-btn" data-action="dec" data-id="${p.id}" title="Disminuir stock (PATCH)">−</button>
              <span class="${stockClass}">${p.stock}</span>
              <button type="button" class="stock-btn" data-action="inc" data-id="${p.id}" title="Aumentar stock (PATCH)">+</button>
            </div>
          </td>
          <td class="text-center">${estadoBadge}</td>
          <td class="text-right">
            <div class="row-actions">
              <button type="button" class="btn btn-outline btn-sm" data-action="edit" data-id="${p.id}">Editar</button>
              <button type="button" class="btn btn-danger btn-sm" data-action="delete" data-id="${p.id}">Eliminar</button>
            </div>
          </td>
        </tr>
      `;
    })
    .join('');
}

// POST (crear) y PUT (actualizar completo)
function abrirModalProducto(producto = null) {
  el.productFormError.classList.add('hidden');
  el.productFormError.textContent = '';

  if (producto) {
    el.modalTitle.textContent = `Editar Producto #${producto.id} (PUT)`;
    el.btnSubmitProduct.textContent = 'Actualizar producto (PUT)';
    el.productId.value = producto.id;
    el.fieldCodigo.value = producto.codigo;
    el.fieldNombre.value = producto.nombre;
    el.fieldDescripcion.value = producto.descripcion || '';
    el.fieldPrecio.value = Number(producto.precio);
    el.fieldStock.value = producto.stock;
    el.fieldCategoria.value = producto.categoria || '';
    el.fieldActivo.checked = Boolean(producto.activo);
  } else {
    el.modalTitle.textContent = 'Nuevo Producto (POST)';
    el.btnSubmitProduct.textContent = 'Crear producto (POST)';
    el.productForm.reset();
    el.productId.value = '';
    el.fieldActivo.checked = true;
  }

  el.productModal.classList.remove('hidden');
  el.fieldCodigo.focus();
}

function cerrarModalProducto() {
  el.productModal.classList.add('hidden');
}

async function guardarProducto(event) {
  event.preventDefault();
  el.productFormError.classList.add('hidden');

  const id = el.productId.value;
  const payload = {
    codigo: el.fieldCodigo.value.trim(),
    nombre: el.fieldNombre.value.trim(),
    descripcion: el.fieldDescripcion.value.trim(),
    precio: Number(el.fieldPrecio.value),
    stock: Number(el.fieldStock.value),
    categoria: el.fieldCategoria.value ? Number(el.fieldCategoria.value) : null,
    activo: el.fieldActivo.checked,
  };

  try {
    const res = id
      ? await apiRequest(`/productos/${id}/`, { method: 'PUT', body: JSON.stringify(payload) })
      : await apiRequest('/productos/', { method: 'POST', body: JSON.stringify(payload) });

    if (!res.ok) {
      el.productFormError.textContent = formatApiErrors(res.data);
      el.productFormError.classList.remove('hidden');
      return;
    }

    cerrarModalProducto();
    showToast(id ? 'Producto actualizado correctamente (PUT).' : 'Producto creado correctamente (POST).', 'success');
    await cargarProductos();
  } catch (err) {
    el.productFormError.textContent = err.message;
    el.productFormError.classList.remove('hidden');
  }
}

// PATCH (ajuste rápido de stock)
async function ajustarStock(id, delta) {
  const producto = state.productos.find((p) => p.id === id);
  if (!producto) return;
  const nuevoStock = Math.max(0, Number(producto.stock) + delta);
  if (nuevoStock === Number(producto.stock)) return;

  try {
    const res = await apiRequest(`/productos/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify({ stock: nuevoStock }),
    });
    if (!res.ok) {
      showToast(formatApiErrors(res.data), 'error');
      return;
    }
    showToast(`Stock de "${producto.nombre}" actualizado a ${nuevoStock} (PATCH).`, 'success');
    await cargarProductos();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// DELETE (eliminar producto)
async function eliminarProducto(id) {
  const producto = state.productos.find((p) => p.id === id);
  if (!producto) return;
  if (!window.confirm(`¿Eliminar el producto "${producto.nombre}" (${producto.codigo})?`)) return;

  try {
    const res = await apiRequest(`/productos/${id}/`, { method: 'DELETE' });
    if (!res.ok) {
      showToast(formatApiErrors(res.data), 'error');
      return;
    }
    showToast(res.data?.mensaje || 'Producto eliminado correctamente (DELETE).', 'success');
    await cargarProductos();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ============================================================================
// AUTENTICACIÓN JWT (POST /api/token/ + GET /api/perfil/)
// ============================================================================

async function sincronizarPerfilJwt() {
  if (!state.accessToken) {
    state.usuario = null;
    actualizarUiJwt();
    return;
  }

  try {
    const res = await apiRequest('/perfil/');
    if (res.ok && res.data?.autenticado) {
      state.usuario = res.data;
    } else {
      cerrarSesionJwt(false);
    }
  } catch {
    state.usuario = null;
  }
  actualizarUiJwt();
}

function actualizarUiJwt() {
  if (state.accessToken && state.usuario) {
    el.jwtDot.className = 'status-dot dot-on';
    el.jwtLabel.textContent = `JWT: ${state.usuario.username}`;
    el.jwtActivePanel.classList.remove('hidden');
    el.jwtForm.classList.add('hidden');

    el.jwtUserName.textContent = `${state.usuario.username} (${state.usuario.nombre_completo})`;
    el.jwtUserRole.textContent = state.usuario.es_superusuario ? 'Superusuario (acceso total)' : 'Usuario sin privilegios de superusuario';
    el.jwtUserGroups.textContent = state.usuario.grupos.length ? state.usuario.grupos.join(', ') : 'Ninguno';
    el.jwtTokenPreview.value = state.accessToken;
  } else {
    el.jwtDot.className = 'status-dot dot-off';
    el.jwtLabel.textContent = 'Iniciar sesión JWT';
    el.jwtActivePanel.classList.add('hidden');
    el.jwtForm.classList.remove('hidden');
  }
}

function abrirModalJwt() {
  el.jwtFormError.classList.add('hidden');
  actualizarUiJwt();
  el.jwtModal.classList.remove('hidden');
}

function cerrarModalJwt() {
  el.jwtModal.classList.add('hidden');
}

async function iniciarSesionJwt(event) {
  event.preventDefault();
  el.jwtFormError.classList.add('hidden');

  const payload = {
    username: el.jwtUsername.value.trim(),
    password: el.jwtPassword.value,
  };

  try {
    const res = await apiRequest('/token/', {
      method: 'POST',
      body: JSON.stringify(payload),
      skipAuth: true,
    });

    if (!res.ok) {
      el.jwtFormError.textContent = formatApiErrors(res.data);
      el.jwtFormError.classList.remove('hidden');
      return;
    }

    state.accessToken = res.data.access;
    state.refreshToken = res.data.refresh;
    localStorage.setItem(TOKEN_STORAGE_KEY, state.accessToken);
    localStorage.setItem(REFRESH_STORAGE_KEY, state.refreshToken);

    await sincronizarPerfilJwt();
    hideAuthBanner();
    cerrarModalJwt();
    showToast(`Token JWT obtenido para "${payload.username}".`, 'success');
    await cargarCategorias();
    await cargarProductos();
  } catch (err) {
    el.jwtFormError.textContent = err.message;
    el.jwtFormError.classList.remove('hidden');
  }
}

function cerrarSesionJwt(notificar = true) {
  state.accessToken = '';
  state.refreshToken = '';
  state.usuario = null;
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  localStorage.removeItem(REFRESH_STORAGE_KEY);
  actualizarUiJwt();
  if (notificar) {
    cerrarModalJwt();
    showToast('Sesión JWT cerrada. Las peticiones ahora se envían sin token.', 'info');
    cargarProductos();
  }
}

// ============================================================================
// EVENTOS
// ============================================================================

let searchTimeout;
el.searchInput.addEventListener('input', () => {
  clearTimeout(searchTimeout);
  searchTimeout = setTimeout(cargarProductos, 250);
});

el.categoryFilter.addEventListener('change', cargarProductos);
el.btnRefresh.addEventListener('click', async () => {
  await cargarCategorias();
  await cargarProductos();
  showToast('Listado actualizado desde la API (GET).', 'info');
});

el.btnNewProduct.addEventListener('click', () => abrirModalProducto(null));
el.btnCloseProductModal.addEventListener('click', cerrarModalProducto);
el.btnCancelProduct.addEventListener('click', cerrarModalProducto);
el.productForm.addEventListener('submit', guardarProducto);

el.tbody.addEventListener('click', (event) => {
  const btn = event.target.closest('button[data-action]');
  if (!btn) return;
  const id = Number(btn.dataset.id);
  const action = btn.dataset.action;

  if (action === 'edit') {
    const producto = state.productos.find((p) => p.id === id);
    if (producto) abrirModalProducto(producto);
  } else if (action === 'delete') {
    eliminarProducto(id);
  } else if (action === 'inc') {
    ajustarStock(id, 1);
  } else if (action === 'dec') {
    ajustarStock(id, -1);
  }
});

el.btnJwtModal.addEventListener('click', abrirModalJwt);
el.btnBannerLogin.addEventListener('click', abrirModalJwt);
el.btnCloseJwtModal.addEventListener('click', cerrarModalJwt);
el.btnCancelJwt.addEventListener('click', cerrarModalJwt);
el.jwtForm.addEventListener('submit', iniciarSesionJwt);
el.btnLogoutJwt.addEventListener('click', () => cerrarSesionJwt(true));

el.btnCopyToken.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(state.accessToken);
    showToast('Access token copiado al portapapeles.', 'success');
  } catch {
    el.jwtTokenPreview.select();
    showToast('Selecciona y copia el token desde el cuadro.', 'info');
  }
});

document.querySelectorAll('.chip-btn').forEach((chip) => {
  chip.addEventListener('click', () => {
    el.jwtUsername.value = chip.dataset.user;
    el.jwtPassword.value = chip.dataset.pass;
  });
});

// Cerrar modales con Escape
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    cerrarModalProducto();
    cerrarModalJwt();
  }
});

// Inicialización
(async function init() {
  await sincronizarPerfilJwt();
  await cargarCategorias();
  await cargarProductos();
})();
