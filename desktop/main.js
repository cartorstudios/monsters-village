// Monsters Village para PC (Electron). Carga el mismo juego de www/.
const { app, BrowserWindow, Menu, globalShortcut, screen } = require('electron');
const path = require('path');

app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');

function crear() {
  // juego vertical: la ventana ocupa casi todo el alto de la pantalla, en proporción de celular
  const wa = screen.getPrimaryDisplay().workAreaSize;
  const h = Math.round(wa.height * 0.94), w = Math.round(h * 9 / 16);
  const win = new BrowserWindow({
    width: w,
    height: h,
    center: true,
    minWidth: 360,
    minHeight: 600,
    backgroundColor: '#14301a',
    title: 'Monsters Village',
    icon: path.join(__dirname, 'app', 'icon.png'),
    autoHideMenuBar: true,
    webPreferences: { contextIsolation: true, sandbox: true }
  });
  Menu.setApplicationMenu(null);
  win.loadFile(path.join(__dirname, 'app', 'index.html'));
  // F11: pantalla completa · Esc: salir de pantalla completa
  win.webContents.on('before-input-event', (e, input) => {
    if (input.type !== 'keyDown') return;
    if (input.key === 'F11') { win.setFullScreen(!win.isFullScreen()); e.preventDefault(); }
    else if (input.key === 'Escape' && win.isFullScreen()) { win.setFullScreen(false); }
  });
  // links externos (privacidad) se abren en el navegador
  win.webContents.setWindowOpenHandler(({ url }) => { require('electron').shell.openExternal(url); return { action: 'deny' }; });
}

app.whenReady().then(crear);
app.on('window-all-closed', () => app.quit());
