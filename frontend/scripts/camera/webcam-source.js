export async function createWebcamSource() {
  const video = document.createElement('video');
  video.autoplay = true;
  video.playsInline = true;
  video.muted = true;

  let resolveReady;
  let rejectReady;
  const ready = new Promise((res, rej) => {
    resolveReady = res;
    rejectReady = rej;
  });

  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: {
        width: { ideal: 1280 },
        height: { ideal: 720 },
        frameRate: { ideal: 60 },
      },
      audio: false,
    });
  } catch (err) {
    rejectReady(err);
    return { video, ready, stop() { void 0; }, getNativeFps: () => 0 };
  }

  video.srcObject = stream;
  const onLoaded = () => {
    video.removeEventListener('loadeddata', onLoaded);
    resolveReady();
  };
  video.addEventListener('loadeddata', onLoaded, { once: true });

  function getNativeFps() {
    const tracks = stream.getVideoTracks();
    if (tracks.length === 0) return 0;
    const settings = tracks[0].getSettings();
    return typeof settings.frameRate === 'number' ? settings.frameRate : 0;
  }

  function stop() {
    for (const track of stream.getTracks()) {
      try { track.stop(); } catch (_) { void 0; }
    }
  }

  return { video, ready, stop, getNativeFps };
}
