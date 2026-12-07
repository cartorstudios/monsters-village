// Monsters Village para PC (Electron). Carga el mismo juego de www/.
const { app, BrowserWindow, Menu, globalShortcut, screen } = require('electron');
const path = require('path');

app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');

function crear() {
  // en PC: horizontal y grande (abre maximizada)
  const wa = screen.getPrimaryDisplay().workAreaSize;
  const win = new BrowserWindow({
    width: Math.min(1600, wa.width),
    height: Math.min(1000, wa.height),
    center: true,
    show: false,
    minWidth: 360,
    minHeight: 600,
    backgroundColor: '#14301a',
    title: 'Monsters Village',
    icon: path.join(__dirname, 'app', 'icon.png'),
    autoHideMenuBar: true,
    webPreferences: { contextIsolation: true, sandbox: true }
  });
  Menu.setApplicationMenu(null);
  win.once('ready-to-show', () => { win.maximize(); win.show(); });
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
