document.addEventListener('DOMContentLoaded',()=>{
  document.querySelectorAll('form[data-confirm]').forEach(form=>form.addEventListener('submit',event=>{if(!confirm(form.dataset.confirm))event.preventDefault();}));
  document.querySelectorAll('input[type="date"]').forEach(input=>{if(!input.min)input.min=new Date().toISOString().slice(0,10);});
  const root=document.documentElement,button=document.getElementById('theme-toggle'),icon=document.getElementById('theme-icon');
  const saved=(()=>{try{return localStorage.getItem('bv_theme_v1')}catch(e){return null}})();
  const preferred=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';
  function applyTheme(theme){root.dataset.theme=theme;if(icon)icon.textContent=theme==='dark'?'☀':'☾';if(button){button.setAttribute('aria-label',theme==='dark'?'Switch to light theme':'Switch to dark theme');const label=button.querySelector('.theme-label');if(label)label.textContent=theme==='dark'?'Light mode':'Dark mode';}try{localStorage.setItem('bv_theme_v1',theme)}catch(e){}}
  applyTheme(saved==='dark'||saved==='light'?saved:preferred);
  const accentMap={red:['#c92335','#a91d2c'],blue:['#2463b5','#174b91'],violet:['#7651b5','#56378d'],green:['#16845d','#106544']};
  let accent=root.dataset.accent||'';
  try{if(!accent)accent=localStorage.getItem('bv_accent_v1')||''}catch(e){}
  if(!accent||!(accent in accentMap))accent='red';
  const colors=accentMap[accent];root.style.setProperty('--primary-red',colors[0]);root.style.setProperty('--primary-red-dark',colors[1]);
  button?.addEventListener('click',()=>applyTheme(root.dataset.theme==='dark'?'light':'dark'));
});
