{
  const all = [...document.querySelectorAll(".player")].map(p => ({ p, a: p.querySelector("audio"), b: p.querySelector(".pp"), t: p.querySelector(".track") }));
  let queue = [];
  const stop = keep => all.forEach(x => { if (x !== keep) x.a.pause(); });
  const start = x => { stop(x); x.a.play(); };
  const next = () => { const x = queue.shift(); if (x) { x.a.currentTime = 0; start(x); } };
  for (const x of all) {
    const draw = () => { x.t.firstElementChild.style.width = 100 * x.a.currentTime / (x.a.duration || 1) + "%"; };
    x.b.onclick = () => { queue = []; x.a.paused ? start(x) : x.a.pause(); };
    x.t.onclick = e => { const r = x.t.getBoundingClientRect(), go = () => { x.a.currentTime = x.a.duration * (e.clientX - r.left) / r.width; }; queue = []; x.a.duration ? go() : x.a.addEventListener("loadedmetadata", go, { once: true }); start(x); };
    x.a.onplay = () => x.b.classList.add("on");
    x.a.onpause = () => x.b.classList.remove("on");
    x.a.ontimeupdate = draw;
    x.a.onended = () => { x.a.currentTime = 0; draw(); setTimeout(next, 400); };
  }
  document.querySelectorAll(".all").forEach(b => { b.onclick = () => { stop(); queue = all.filter(x => b.closest(".row").contains(x.p)); next(); }; });
}
