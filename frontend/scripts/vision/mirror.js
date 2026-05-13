export function mirrorPoint(landmark) {
  return { x: 1.0 - landmark.x, y: landmark.y, z: landmark.z ?? 0.0 };
}

export function mirrorHandedness(name) {
  return String(name).toLowerCase().startsWith('left') ? 'right' : 'left';
}

export function buildMirroredHands(result) {
  const hands = [];
  const landmarksList = result?.landmarks ?? [];
  const handednessList = result?.handedness ?? [];
  for (let i = 0; i < landmarksList.length; i += 1) {
    const lms = landmarksList[i];
    const cat = handednessList[i]?.[0];
    if (!cat || !Array.isArray(lms)) continue;
    hands.push({
      handedness: mirrorHandedness(cat.categoryName),
      confidence: typeof cat.score === 'number' ? cat.score : 1.0,
      points: lms.map(mirrorPoint),
    });
  }
  return hands;
}
