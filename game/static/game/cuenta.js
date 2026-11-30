/* Primal Echo: cuenta del jugador con Firebase (la misma del juego de PC y de la app de Android). */
import { initializeApp } from 'https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js';
import {
  getAuth, onAuthStateChanged, signInWithEmailAndPassword, createUserWithEmailAndPassword,
  updateProfile, sendPasswordResetEmail, signOut,
} from 'https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js';
import { getFirestore, doc, getDoc, setDoc, serverTimestamp } from 'https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js';

// Configuración pública de la app web "Primal Echo Web" (proyecto primal-echo-auth).
// La seguridad la ponen las reglas de Firestore: cada jugador solo lee y escribe jugadores/{uid}.
const firebaseConfig = {
  apiKey: 'AIzaSyCI865l-au4OAfv1VZL8zTyPYJA5Z_V-uU',
  authDomain: 'primal-echo-auth.firebaseapp.com',
  projectId: 'primal-echo-auth',
  storageBucket: 'primal-echo-auth.firebasestorage.app',
  messagingSenderId: '241333666283',
  appId: '1:241333666283:web:6d42a251d3fca8a2be59ae',
};

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const db = getFirestore(app);
auth.languageCode = 'es';

const ERRORES = {
  'auth/invalid-credential': 'Correo o contraseña incorrectos.',
  'auth/invalid-login-credentials': 'Correo o contraseña incorrectos.',
  'auth/wrong-password': 'Correo o contraseña incorrectos.',
  'auth/user-not-found': 'Correo o contraseña incorrectos.',
  'auth/invalid-email': 'Escribe un correo electrónico válido.',
  'auth/missing-email': 'Escribe tu correo electrónico.',
  'auth/email-already-in-use': 'Ese correo ya tiene una cuenta. Inicia sesión.',
  'auth/weak-password': 'La contraseña debe tener al menos 6 caracteres.',
  'auth/missing-password': 'Escribe tu contraseña.',
  'auth/too-many-requests': 'Demasiados intentos. Espera un momento y vuelve a intentarlo.',
  'auth/network-request-failed': 'Sin conexión. Revisa tu internet e inténtalo de nuevo.',
};
const textoError = error => ERRORES[error?.code] || 'No se pudo completar. Inténtalo de nuevo.';

function mostrarError(form, texto) {
  const caja = form.querySelector('[data-form-error]');
  if (!caja) return;
  caja.textContent = texto || '';
  caja.hidden = !texto;
}

function enviando(form, activo) {
  form.querySelectorAll('button[type="submit"]').forEach(b => { b.disabled = activo; });
  form.setAttribute('aria-busy', String(activo));
}

function irAProgreso() {
  if (location.pathname === '/mi-progreso/') document.querySelectorAll('dialog[open]').forEach(d => d.close());
  else location.assign('/mi-progreso/');
}

// ---------------------------------------------------------------- inicio de sesión
const loginForm = document.getElementById('loginForm');
loginForm?.addEventListener('submit', async event => {
  event.preventDefault();
  mostrarError(loginForm, '');
  const correo = loginForm.correo.value.trim();
  const contrasena = loginForm.contrasena.value;
  enviando(loginForm, true);
  try {
    await signInWithEmailAndPassword(auth, correo, contrasena);
    loginForm.reset();
    irAProgreso();
  } catch (error) {
    mostrarError(loginForm, textoError(error));
  } finally {
    enviando(loginForm, false);
  }
});

document.querySelector('[data-recuperar]')?.addEventListener('click', async () => {
  if (!loginForm) return;
  const correo = loginForm.correo.value.trim();
  if (!correo) { mostrarError(loginForm, 'Escribe tu correo y vuelve a pulsar «¿Olvidaste tu contraseña?».'); return; }
  try {
    await sendPasswordResetEmail(auth, correo);
    mostrarError(loginForm, '');
    const aviso = loginForm.querySelector('[data-form-ok]');
    if (aviso) { aviso.textContent = 'Te enviamos un correo para cambiar tu contraseña.'; aviso.hidden = false; }
  } catch (error) {
    mostrarError(loginForm, textoError(error));
  }
});

// ---------------------------------------------------------------- registro
const registroForm = document.getElementById('registroForm');
registroForm?.addEventListener('submit', async event => {
  event.preventDefault();
  mostrarError(registroForm, '');
  const nombre = registroForm.nombre.value.trim();
  const correo = registroForm.correo.value.trim();
  const contrasena = registroForm.contrasena.value;
  if (!nombre) { mostrarError(registroForm, 'Escribe tu nombre de jugador.'); return; }
  if (contrasena !== registroForm.confirmar.value) { mostrarError(registroForm, 'Las contraseñas no coinciden.'); return; }
  enviando(registroForm, true);
  try {
    const { user } = await createUserWithEmailAndPassword(auth, correo, contrasena);
    await updateProfile(user, { displayName: nombre });
    // Mismo documento que crea el juego al registrarse (GuardadoNube.CrearPerfil).
    await setDoc(doc(db, 'jugadores', user.uid), { nombre, correo, creado: serverTimestamp() }, { merge: true });
    pintarCuenta(user);
    registroForm.reset();
    irAProgreso();
  } catch (error) {
    mostrarError(registroForm, textoError(error));
  } finally {
    enviando(registroForm, false);
  }
});

// ---------------------------------------------------------------- cerrar sesión
document.querySelectorAll('[data-logout]').forEach(boton => boton.addEventListener('click', async () => {
  await signOut(auth);
  if (location.pathname !== '/mi-progreso/') location.assign('/');
}));

// ---------------------------------------------------------------- estado de la cuenta en todo el sitio
function pintarCuenta(user) {
  document.documentElement.dataset.sesion = user ? 'si' : 'no';
  document.querySelectorAll('[data-auth="in"]').forEach(el => { el.hidden = !user; });
  document.querySelectorAll('[data-auth="out"]').forEach(el => { el.hidden = !!user; });
  const nombre = user ? (user.displayName || user.email.split('@')[0]) : '';
  document.querySelectorAll('[data-user-name]').forEach(el => { el.textContent = nombre; });
}

onAuthStateChanged(auth, user => {
  pintarCuenta(user);
  if (document.getElementById('progreso-jugador')) cargarProgreso(user);
});

// ---------------------------------------------------------------- página "Mi progreso"
const NIVELES = [
  ['Nivel_00', 'Claro del Despertar', 'Tutorial'],
  ['Nivel_01', 'Valle del Eco', 'Nivel 1'],
  ['Nivel_02', 'Instalaciones abandonadas', 'Nivel 2'],
];

function nombreNivel(escena) {
  const n = NIVELES.find(([prefijo]) => (escena || '').startsWith(prefijo));
  return n ? { nombre: n[1], etiqueta: n[2] } : { nombre: (escena || '—').replaceAll('_', ' '), etiqueta: '' };
}

const bonito = id => String(id).replace(/[_-]+/g, ' ').replace(/^\w/, c => c.toUpperCase());

function poner(campo, valor) {
  document.querySelectorAll(`[data-campo="${campo}"]`).forEach(el => { el.textContent = valor; });
}

function lista(campo, valores, vacio) {
  const ul = document.querySelector(`[data-lista="${campo}"]`);
  if (!ul) return;
  ul.replaceChildren();
  if (!valores?.length) { const li = document.createElement('li'); li.className = 'vacio'; li.textContent = vacio; ul.append(li); return; }
  valores.forEach(v => { const li = document.createElement('li'); li.textContent = bonito(v); ul.append(li); });
}

function vista(nombre) {
  document.querySelectorAll('[data-vista]').forEach(el => { el.hidden = el.dataset.vista !== nombre; });
}

async function cargarProgreso(user) {
  if (!user) { vista('sin-sesion'); return; }
  vista('cargando');
  try {
    const snap = await getDoc(doc(db, 'jugadores', user.uid));
    const d = snap.exists() ? snap.data() : {};
    poner('correo', user.email);
    if (!d.nivelActual) { vista('sin-partida'); return; }

    const nivel = nombreNivel(d.nivelActual);
    poner('nivel', nivel.nombre);
    poner('nivel-etiqueta', nivel.etiqueta);
    poner('checkpoint', d.checkpoint || 'Inicio del nivel');
    poner('corazones', d.corazonesMax ?? 0);
    poner('frutas', d.frutas ?? 0);
    poner('nucleos', d.nucleos ?? 0);
    poner('fragmentos', d.fragmentos ?? 0);
    poner('chips', (d.chips || []).length);
    poner('llave', d.llaveBase ? 'Recogida' : 'Sin recoger');
    const fecha = d.actualizado?.toDate?.();
    poner('actualizado', fecha ? fecha.toLocaleString('es-MX', { dateStyle: 'long', timeStyle: 'short' }) : '—');

    const jefes = d.jefesDerrotados || [];
    let vencidos = 0;
    document.querySelectorAll('[data-jefe]').forEach(card => {
      const vencido = jefes.includes(card.dataset.jefe);
      if (vencido) vencidos++;
      card.classList.toggle('is-vencido', vencido);
      card.querySelector('.estado-jefe').textContent = vencido ? 'Derrotado' : 'Pendiente';
    });
    poner('jefes', `${vencidos} de ${document.querySelectorAll('[data-jefe]').length}`);

    lista('mejoras', d.mejoras, 'Todavía no tienes mejoras.');
    lista('piezas', d.piezas, 'Ninguna pieza del arco todavía.');
    vista('partida');
  } catch (error) {
    console.error('Primal Echo: no se pudo leer el progreso', error);
    vista('error');
  }
}
