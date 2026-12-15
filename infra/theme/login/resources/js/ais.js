const pref = localStorage.getItem('theme') || 'system';
document.documentElement.dataset.ais = pref === 'system'
  ? (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
  : pref;
