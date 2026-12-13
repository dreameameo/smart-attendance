(() => {
  const $ = id => document.getElementById(id);
  const video = $('video'), overlay = $('overlay'), btn = $('camBtn'), box = $('statusBox'), log = $('logList');
  const csrf = document.querySelector('meta[name=csrf]').content;
  const grab = document.createElement('canvas');
  let stream = null, timer = null, busy = false;
  const COLORS = {success: '#16a34a', duplicate: '#0ea5e9', closed: '#f59e0b', unknown: '#dc2626'};

  const setStatus = (cls, html) => { box.className = 'alert alert-' + cls + ' mb-0'; box.innerHTML = html; };

  async function start() {
    try {
      stream = await navigator.mediaDevices.getUserMedia({video: {width: 640, height: 480, facingMode: 'user'}});
      video.srcObject = stream; await video.play();
      btn.innerHTML = '<i class="fa fa-stop"></i> Matikan Kamera'; btn.className = 'btn btn-danger';
      timer = setInterval(tick, 1000);
      setStatus('secondary', '<i class="fa fa-camera"></i> Kamera aktif. Hadapkan wajah ke kamera.');
    } catch (e) {
      setStatus('danger', 'Kamera tidak dapat diakses. Izinkan akses kamera dan buka lewat localhost atau HTTPS.');
    }
  }
  function stop() {
    clearInterval(timer); stream?.getTracks().forEach(t => t.stop()); video.srcObject = null;
    overlay.getContext('2d').clearRect(0, 0, overlay.width, overlay.height);
    btn.innerHTML = '<i class="fa fa-video"></i> Aktifkan Kamera'; btn.className = 'btn btn-primary';
    setStatus('secondary', 'Kamera nonaktif.');
  }

  async function tick() {
    if (busy || !video.videoWidth) return;
    busy = true;
    const w = 480, h = Math.round(video.videoHeight * w / video.videoWidth);
    grab.width = w; grab.height = h;
    grab.getContext('2d').drawImage(video, 0, 0, w, h);
    try {
      const r = await fetch('/api/recognize', {method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf},
        body: JSON.stringify({image: grab.toDataURL('image/jpeg', 0.7)})});
      const d = await r.json();
      if (r.ok) { draw(d); report(d.faces); }
      else if (r.status === 401) location.href = '/login';
    } catch (e) { /* abaikan error jaringan sesaat */ }
    busy = false;
  }

  function draw(d) {
    overlay.width = overlay.clientWidth; overlay.height = overlay.clientHeight;
    const ctx = overlay.getContext('2d');
    const sx = overlay.width / d.width, sy = overlay.height / d.height;
    ctx.clearRect(0, 0, overlay.width, overlay.height);
    ctx.lineWidth = 3; ctx.font = '600 15px sans-serif';
    d.faces.forEach(f => {
      const [l, t, r, b] = f.box, c = COLORS[f.status] || '#dc2626';
      ctx.strokeStyle = c; ctx.strokeRect(l * sx, t * sy, (r - l) * sx, (b - t) * sy);
      const tw = ctx.measureText(f.name).width + 12;
      ctx.fillStyle = c; ctx.fillRect(l * sx, t * sy - 24, tw, 24);
      ctx.fillStyle = '#fff'; ctx.fillText(f.name, l * sx + 6, t * sy - 7);
    });
  }

  function report(faces) {
    if (!faces.length) return setStatus('secondary', 'Tidak ada wajah terdeteksi.');
    const f = faces.find(x => x.status === 'success') || faces[0];
    if (f.status === 'success') {
      setStatus('success', `<i class="fa fa-circle-check"></i> <b>Absensi berhasil</b>: ${esc(f.name)} (${f.att_status}) pukul ${f.jam}`);
      const li = document.createElement('li');
      li.className = 'list-group-item d-flex justify-content-between';
      li.innerHTML = `<span>${esc(f.name)}</span><span class="text-muted">${f.att_status} · ${f.jam}</span>`;
      log.prepend(li);
    } else if (f.status === 'duplicate') {
      setStatus('info', `<i class="fa fa-circle-info"></i> ${esc(f.name)} sudah absen hari ini (${f.att_status}, ${f.jam}).`);
    } else if (f.status === 'closed') {
      setStatus('warning', `<i class="fa fa-clock"></i> Absensi sudah ditutup untuk hari ini.`);
    } else {
      setStatus('danger', '<i class="fa fa-circle-xmark"></i> <b>Gagal</b>: wajah tidak dikenali.');
    }
  }
  const esc = s => s.replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  btn.addEventListener('click', () => stream ? stop() : start());
})();
