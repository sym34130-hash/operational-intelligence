'use strict';
// Keep only known display groups and integer permutations across Clear-Site-Data.
function displayOrders(){
 const safe=[];
 try{
  for(const key of Object.keys(localStorage)){
   if(!/^oi\.display\.v1\.(factu\.(menu(-exec)?|pilot|diagnostic|network|history|ko|data)|liv\.(home(-exec)?|dist|diag|net|history|ko|data))$/.test(key))continue;
   try{
    const raw=localStorage.getItem(key);
    if(!raw||raw.length>8192)continue;
    const groups=JSON.parse(raw),out={};
    for(const [name,order] of Object.entries(groups)){
     const cockpit=/\.(?:factu\.menu|liv\.home)(?:-exec)?$/.test(key);
     const match=(cockpit&&/^essentials-(5)$/.exec(name))||/^(?:scores|priority|analysis|follow|queue|exec|tasks|bottom|measures|main|net|map|detail|data|tools|family\d{1,2})-([1-9]\d?)$/.exec(name);
     if(match&&Array.isArray(order)&&order.length===Number(match[1])&&order.every((v,i)=>Number.isInteger(v)&&order.includes(i)))out[name]=order;
    }
    if(Object.keys(out).length)safe.push([key,JSON.stringify(out)]);
   }catch{}
  }
 }catch{}
 return safe;
}
document.getElementById('logout').addEventListener('click',async()=>{
 const button=document.getElementById('logout'),status=document.getElementById('logoutStatus');button.disabled=true;
 try{
  const preferences=displayOrders();
  await OISessionCache.logout();
  try{for(const [k,v] of preferences)localStorage.setItem(k,v)}catch{}
  location.replace('/login');
 }catch(e){status.textContent='Déconnexion ou effacement local non confirmé. Réessayez et fermez les onglets ouverts.';button.disabled=false}
});
