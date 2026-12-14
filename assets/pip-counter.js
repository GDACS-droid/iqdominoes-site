const spanish = document.documentElement.lang === 'es';
const emptyHand = document.getElementById('hand').textContent;
const pipLabel = spanish ? 'punto' : 'pip';
const tileLabel = spanish ? 'ficha' : 'tile';
const ends = document.getElementById('ends');
const tiles = document.getElementById('tiles');
const clear = document.getElementById('clear');
const hand = new Map();
let end = 0;

// Positions read left to right across a three-by-three face.
const patterns = ['', '5', '19', '159', '1379', '13579', '134679', '1345679', '12346789', '123456789'];
const faces = patterns.map(pattern => {
  const face = document.createElement('span');
  face.className = 'face';
  for (const position of pattern) {
    const pip = document.createElement('i');
    const index = Number(position) - 1;
    pip.style.gridRow = 1 + Math.floor(index / 3);
    pip.style.gridColumn = 1 + index % 3;
    face.append(pip);
  }
  return face;
});

function showTile(button, left, right, label) {
  const domino = document.createElement('span');
  domino.className = 'domino';
  domino.setAttribute('aria-hidden', 'true');
  domino.append(faces[left].cloneNode(true), faces[right].cloneNode(true));
  button.replaceChildren(domino, document.createTextNode(label));
}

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
    if (tile.textContent !== tileName(n)) {
      showTile(tile, Math.min(end, n), Math.max(end, n), tileName(n));
    }
    tile.setAttribute('aria-label', (spanish ? 'Ficha ' : 'Tile ') + tileName(n).replace('–', spanish ? ' y ' : ' and '));
    tile.setAttribute('aria-pressed', String(hand.has(tileName(n))));
  }
}

for (let n = 0; n <= 9; n++) {
  const number = document.createElement('button');
  showTile(number, n, n, String(n));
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
