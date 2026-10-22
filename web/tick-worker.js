// Nhịp lấy mẫu chạy trong Worker: timer của tab nền bị Firefox bóp, timer trong Worker thì không.
let hen = null;
onmessage = (e) => {
  clearInterval(hen);
  if (e.data?.chuKyMs > 0) hen = setInterval(() => postMessage(performance.now()), e.data.chuKyMs);
};
