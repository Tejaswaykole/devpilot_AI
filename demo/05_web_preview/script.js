let count = 0;
const counterEl = document.getElementById('counter');
const btn = document.getElementById('inc-btn');

if (btn && counterEl) {
  btn.addEventListener('click', () => {
    count += 1;
    counterEl.textContent = `Count: ${count}`;
  });
}
