const spanish = document.documentElement.lang === 'es';
const emptyHand = document.getElementById('hand').textContent;
const pipLabel = spanish ? 'punto' : 'pip';
const tileLabel = spanish ? 'ficha' : 'tile';
const ends = document.getElementById('ends');
const tiles = document.getElementById('tiles');
const clear = document.getElementById('clear');
const hand = new Map();
let end = 0;

function tileName(other) {
  return Math.min(end, other) + '–' + Math.max(end, other);
}

function render() {
  let pips = 0;
  for (const value of hand.values()) pips += value;
  document.getElementById('total').textContent =
    pips + ' ' + pipLabel + (pips === 1 ? '' : 's') + ' · ' +
    hand.size + ' ' + tileLabel + (hand.size === 1 ? '' : 's');
  document.getElementById('hand').textContent = hand.size ? [...hand.keys()].join(', ') : emptyHand;
  clear.disabled = hand.size === 0;
  for (let n = 0; n <= 9; n++) {
    ends.children[n].setAttribute('aria-pressed', String(n === end));
    const tile = tiles.children[n];
    tile.textContent = tileName(n);
    tile.setAttribute('aria-label', (spanish ? 'Ficha ' : 'Tile ') + tileName(n).replace('–', spanish ? ' y ' : ' and '));
    tile.setAttribute('aria-pressed', String(hand.has(tileName(n))));
  }
}

for (let n = 0; n <= 9; n++) {
  const number = document.createElement('button');
  number.textContent = n;
  number.onclick = () => { end = n; render(); };
  ends.append(number);
  const tile = document.createElement('button');
  tile.onclick = () => {
    const name = tileName(n);
    if (hand.has(name)) hand.delete(name);
    else hand.set(name, end + n);
    render();
  };
  tiles.append(tile);
}
clear.onclick = () => {
  hand.clear();
  end = 0;
  render();
  ends.firstElementChild.focus();
};
render();
document.getElementById('counter').hidden = false;
