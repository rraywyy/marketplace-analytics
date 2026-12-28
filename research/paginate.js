topic=>{
const main=document.querySelector("main"), header=main.querySelector("header");
const content=[...main.children].slice(1,-2);
const code=main.querySelectorAll("pre");
const head=text=>{let h=document.createElement("h2");h.textContent=text;return h};
const groups=topic==="products"?
  [content.slice(0,8),content.slice(10,15),[head("Наличие ключевых товаров"),...content.slice(8,10),...content.slice(15,-1)]]:
  [content.slice(0,8),content.slice(8,12),content.slice(12,-1)];
groups.push([content.at(-1),head("Приложение 1. Подготовка данных в DuckDB"),code[0]],
  [head("Приложение 2. Расчёт показателей"),code[1]]);
main.replaceChildren();
return groups.map((group,i)=>{
  const article=document.createElement("article"), box=document.createElement("div"), foot=document.createElement("footer");
  foot.innerHTML='<span>АНАЛИТИКА ПРОДАЖ　 /　 2023</span><span>'+(i+1)+'　/　5</span>';
  box.append(...group);article.append(header.cloneNode(true),box,foot);main.append(article);
  let zoom=1;while(box.getBoundingClientRect().bottom>foot.getBoundingClientRect().top-15 && zoom>.7){
    zoom-=.01;box.style.zoom=zoom;
  }
  return Math.round(foot.getBoundingClientRect().top-box.getBoundingClientRect().bottom);
})
      }
