'use strict';
document.getElementById('logout').addEventListener('click',async()=>{
 const button=document.getElementById('logout'),status=document.getElementById('logoutStatus');button.disabled=true;
 try{
  const results=await Promise.allSettled(['factu','driver','liv'].map(m=>OISessionCache.clear(m)));
  const r=await fetch('/api/logout',{method:'POST',headers:{'X-OI-Request':'1'}});
  if(!r.ok)throw Error('Déconnexion non confirmée');
  if(results.some(r=>r.status==='rejected'))status.textContent='Effacement local partiellement non confirmé. Fermer cet onglet.';
  location.replace('/login');
 }catch(e){status.textContent=e.message;button.disabled=false}
});
