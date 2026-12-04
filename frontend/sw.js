self.addEventListener('install', e => { self.skipWaiting(); });
self.addEventListener('fetch', e => { /* online-first: o app é sempre online (sem modo offline) */ });
