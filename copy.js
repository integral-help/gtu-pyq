(function(){var b=document.getElementById('cp');if(!b)return;
b.addEventListener('click',function(){
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(location.href).catch(function(){});}
else{var t=document.createElement('textarea');t.value=location.href;document.body.appendChild(t);t.select();
try{document.execCommand('copy');}catch(e){}document.body.removeChild(t);}
b.textContent='Link copied';b.dataset.done='1';
setTimeout(function(){b.textContent='Copy share link';b.dataset.done='0';},1600);});})();