const load=()=>{try{return JSON.parse(localStorage.getItem('crate'))||[]}catch(e){return[]}};
const save=c=>{try{localStorage.setItem('crate',JSON.stringify(c))}catch(e){}};
function add(b){const o=document.getElementById('option'),n=document.getElementById('qty').value,c=load();
c.push(b.dataset.name+' | '+(o?o.value:b.dataset.price)+' | x'+Math.max(1,parseInt(n)||1));save(c);b.textContent='Added. Add again?'}
const out=document.getElementById('order');
if(out){out.value=load().join('\n')||'Your crate is empty.'}
function copy(){out.select();navigator.clipboard&&navigator.clipboard.writeText(out.value)}
function clearCrate(){save([]);out.value='Your crate is empty.'}
const grid=document.querySelector('.grid');
if(grid){const plain=t=>t.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
const q=grid.dataset.search?plain(new URLSearchParams(location.search).get('q')||''):'';
const all=[...grid.children],found=all.filter(c=>plain(c.textContent).includes(q));
const size=+grid.dataset.size,total=Math.max(1,Math.ceil(found.length/size)),bar=document.querySelector('.pager');
function show(){const n=Math.min(total,Math.max(1,parseInt(location.hash.slice(2))||1));
all.forEach(c=>c.hidden=true);found.slice((n-1)*size,n*size).forEach(c=>c.hidden=false);
bar.innerHTML='';const btn=(label,to,off)=>{const b=document.createElement('button');b.textContent=label;b.disabled=off;
b.onclick=()=>{location.hash='p'+to;scrollTo(0,0)};bar.append(b)};
if(total>1){btn('‹ Prev',n-1,n==1);for(let i=1;i<=total;i++)if(i==1||i==total||Math.abs(i-n)<2)btn(i,i,i==n);btn('Next ›',n+1,n==total)}
if(!found.length)bar.textContent='No products found. Try a shorter word.'}
addEventListener('hashchange',show);show()}