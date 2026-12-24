// Start-up. A link with `t=` opens the viewer (Three.js loads only then). A link without it shows the index of towns.
import { decodeHash, readKey, withKey } from './hash';
import './style.css';
import './landing.css';
import { showLanding } from './landing';

const inTown = (): boolean => decodeHash(location.hash).town !== undefined;
const town = inTown();
document.documentElement.classList.toggle('landing', !town);

// Between the index and a town the page reloads, so that each side starts clean. Back and forward use the same path.
// The key of the friends layer (`h=`) goes along when a link in the page changes the hash. A new key starts clean.
window.addEventListener('hashchange', (e) => {
  const before = readKey(new URL(e.oldURL).hash);
  const now = readKey(location.hash);
  if (before && !now) history.replaceState(null, '', `#${withKey(location.hash.slice(1), before)}`);
  if (inTown() !== town || (now && now !== before)) location.reload();
});

if (town) void import('./main');
else void showLanding(import.meta.env.BASE_URL.replace(/\/?$/, '/') + 'towns/'); // in this file, not in a second download: the layout comes first
