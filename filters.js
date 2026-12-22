(function(){var row=document.getElementById('filt'),season='',year='';
row.addEventListener('click',function(e){var b=e.target.closest('.chip');if(!b)return;
[].slice.call(row.querySelectorAll('.chip')).forEach(function(c){c.setAttribute('aria-pressed',c===b?'true':'false');});
season=b.dataset.season||'';year=b.dataset.year||'';
[].slice.call(document.querySelectorAll('section.yblock')).forEach(function(sec){
var keepYear=!year||sec.dataset.year===year,any=false;
[].slice.call(sec.querySelectorAll('li')).forEach(function(li){
var ok=keepYear&&(!season||li.dataset.season===season);
li.style.display=ok?'':'none';if(ok)any=true;});
sec.style.display=any?'':'none';});});})();