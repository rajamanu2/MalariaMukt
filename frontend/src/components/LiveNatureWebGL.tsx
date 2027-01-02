import { useEffect, useRef, useState } from "react";

interface Props {
  enabled?: boolean;
  dark?: boolean;
}

const SCENE_URLS = [
  "/images/bg-forest-sunrise.jpg",
  "/images/bg-forest-waterfall.jpg",
] as const;

const VERTEX_SRC = `
attribute vec2 a_pos;
varying vec2 v_uv;
void main() {
  v_uv = a_pos * 0.5 + 0.5;
  gl_Position = vec4(a_pos, 0.0, 1.0);
}
`;

// Texture-driven 4K Living Nature Video Wallpaper Shader
const FRAGMENT_SRC = `
precision highp float;
varying vec2 v_uv;

uniform sampler2D u_tex0;
uniform sampler2D u_tex1;
uniform vec2 u_res;
uniform vec2 u_texRes0;
uniform vec2 u_texRes1;
uniform float u_time;
uniform vec2 u_mouse;
uniform float u_dark;
uniform float u_mix;
uniform float u_ready;

float hash(vec2 p) {
  p = fract(p * vec2(127.1, 311.7));
  p += dot(p, p + 34.123);
  return fract(p.x * p.y);
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash(i + vec2(0.0, 0.0)), hash(i + vec2(1.0, 0.0)), u.x),
    mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
    u.y
  );
}

float fbm(vec2 p) {
  float v = 0.0;
  float a = 0.5;
  for (int i = 0; i < 4; i++) {
    v += a * noise(p);
    p = p * 2.03 + vec2(11.3, 7.1);
    a *= 0.5;
  }
  return v;
}

// Object-fit: cover UV mapping so 16:9 4K photos never stretch on any viewport
vec2 coverUV(vec2 uv, vec2 screenRes, vec2 texRes) {
  float screenAspect = screenRes.x / max(screenRes.y, 1.0);
  float texAspect = texRes.x / max(texRes.y, 1.0);
  vec2 scale = vec2(1.0);
  if (screenAspect > texAspect) {
    scale.y = texAspect / screenAspect;
  } else {
    scale.x = screenAspect / texAspect;
  }
  return (uv - 0.5) * scale + 0.5;
}

vec3 sampleLivingScene(sampler2D tex, vec2 uv, vec2 texRes, float t, vec2 m, float phaseOffset) {
  vec2 baseUv = coverUV(uv, u_res, texRes);

  // 1. Slow cinematic 3D Ken Burns drone pan & zoom (1.04 - 1.11) + mouse 3D parallax
  float zoom = 1.075 + 0.035 * sin(t * 0.14 + phaseOffset);
  vec2 pan = vec2(
    sin(t * 0.11 + phaseOffset) * 0.016,
    cos(t * 0.09 + phaseOffset) * 0.010
  );
  vec2 parallax = (m - 0.5) * vec2(0.022, 0.014);
  vec2 camUv = (baseUv - 0.5) / zoom + 0.5 + pan + parallax;

  // 2. Subtle organic wind-sway UV ripple in upper/mid forest canopy
  float canopyMask = smoothstep(0.28, 0.78, uv.y) * smoothstep(0.99, 0.80, uv.y);
  float windWaveX = sin(camUv.y * 16.0 + t * 1.15 + camUv.x * 5.0) * 0.0014
                  + sin(camUv.y * 31.0 - t * 1.65) * 0.0007;
  float windWaveY = cos(camUv.x * 14.0 + t * 0.95) * 0.0008;
  camUv += vec2(windWaveX, windWaveY) * canopyMask;

  // 3. Realistic flowing water shimmer/ripple in lower river / waterfall pool
  float waterMask = smoothstep(0.36, 0.06, uv.y);
  float rippleX = sin(camUv.y * 65.0 - t * 2.8 + camUv.x * 18.0) * 0.0022;
  float rippleY = cos(camUv.x * 48.0 + t * 2.1) * 0.0011;
  camUv += vec2(rippleX, rippleY) * waterMask;

  camUv = clamp(camUv, 0.002, 0.998);
  vec3 col = texture2D(tex, camUv).rgb;

  // Subtle sunlit water sparkle in the lower water region
  float glint = pow(max(0.0, sin(camUv.x * 75.0 + t * 2.4) * cos(camUv.y * 90.0 - t * 3.1)), 6.0);
  col += vec3(0.95, 0.98, 0.90) * glint * waterMask * 0.14;

  return col;
}

void main() {
  if (u_ready < 0.5) {
    gl_FragColor = vec4(0.08, 0.20, 0.18, 1.0);
    return;
  }

  vec2 uv = v_uv;
  float t = u_time;

  vec3 col0 = sampleLivingScene(u_tex0, uv, u_texRes0, t, u_mouse, 0.0);
  vec3 col = col0;
  if (u_mix > 0.001) {
    vec3 col1 = sampleLivingScene(u_tex1, uv, u_texRes1, t, u_mouse, 2.4);
    col = mix(col0, col1, u_mix);
  }

  // 4. Subtle volumetric drifting morning mist wisps
  float mistNoise = fbm(vec2(uv.x * 2.6 + t * 0.022 + (u_mouse.x - 0.5) * 0.08, uv.y * 4.2));
  float mistBand = exp(-pow((uv.y - 0.52) * 3.8, 2.0)) * smoothstep(0.42, 0.85, mistNoise);
  col = mix(col, vec3(0.94, 0.98, 0.96), mistBand * (0.15 - u_dark * 0.09));

  // 5. Soft pulsing diagonal golden sunbeams from upper canopy
  float rayCoord = uv.x * 1.45 - uv.y * 0.65;
  float ray1 = smoothstep(0.55, 0.98, sin(rayCoord * 7.5 + t * 0.22) * 0.5 + 0.5);
  float ray2 = smoothstep(0.62, 0.99, sin(rayCoord * 13.0 - t * 0.16) * 0.5 + 0.5);
  float rayFade = smoothstep(0.18, 0.92, uv.y) * smoothstep(0.0, 0.65, uv.x);
  float pulse = 0.82 + 0.18 * sin(t * 0.55);
  vec3 beamCol = mix(vec3(1.0, 0.94, 0.78), vec3(0.55, 0.82, 0.92), u_dark);
  col += beamCol * (ray1 * 0.055 + ray2 * 0.035) * rayFade * pulse;

  // Dark-theme twilight grading so dark-mode glass UI remains super legible
  if (u_dark > 0.01) {
    vec3 nightGrade = col * vec3(0.46, 0.56, 0.66);
    col = mix(col, nightGrade, u_dark);
  }

  // Gentle edge vignette for natural depth
  float vig = smoothstep(1.38, 0.42, length((uv - 0.5) * vec2(1.1, 1.0)));
  col *= mix(0.88, 1.0, vig);

  gl_FragColor = vec4(col, 1.0);
}
`;

function compileShader(gl: WebGLRenderingContext, type: number, source: string): WebGLShader | null {
  const shader = gl.createShader(type);
  if (!shader) return null;
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    gl.deleteShader(shader);
    return null;
  }
  return shader;
}

function createPlaceholderTexture(gl: WebGLRenderingContext): WebGLTexture | null {
  const tex = gl.createTexture();
  if (!tex) return null;
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texImage2D(
    gl.TEXTURE_2D,
    0,
    gl.RGBA,
    1,
    1,
    0,
    gl.RGBA,
    gl.UNSIGNED_BYTE,
    new Uint8Array([20, 52, 42, 255])
  );
  return tex;
}

export function LiveNatureWebGL({ enabled = true, dark = false }: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const darkRef = useRef(dark);
  const [webglReady, setWebglReady] = useState(false);
  const [fallback, setFallback] = useState(false);

  useEffect(() => {
    darkRef.current = dark;
  }, [dark]);

  useEffect(() => {
    if (!enabled) {
      setWebglReady(false);
      return;
    }
    const canvas = canvasRef.current;
    if (!canvas) return;

    const gl =
      (canvas.getContext("webgl", {
        alpha: false,
        antialias: false,
        depth: false,
        stencil: false,
        powerPreference: "low-power",
      }) as WebGLRenderingContext | null) ||
      (canvas.getContext("experimental-webgl") as WebGLRenderingContext | null);

    if (!gl) {
      setFallback(true);
      return;
    }

    const vs = compileShader(gl, gl.VERTEX_SHADER, VERTEX_SRC);
    const fs = compileShader(gl, gl.FRAGMENT_SHADER, FRAGMENT_SRC);
    if (!vs || !fs) {
      setFallback(true);
      return;
    }

    const program = gl.createProgram();
    if (!program) {
      setFallback(true);
      return;
    }
    gl.attachShader(program, vs);
    gl.attachShader(program, fs);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      gl.deleteProgram(program);
      setFallback(true);
      return;
    }
    gl.useProgram(program);

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(
      gl.ARRAY_BUFFER,
      new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]),
      gl.STATIC_DRAW
    );

    const posLoc = gl.getAttribLocation(program, "a_pos");
    gl.enableVertexAttribArray(posLoc);
    gl.vertexAttribPointer(posLoc, 2, gl.FLOAT, false, 0, 0);

    const uTex0 = gl.getUniformLocation(program, "u_tex0");
    const uTex1 = gl.getUniformLocation(program, "u_tex1");
    const uRes = gl.getUniformLocation(program, "u_res");
    const uTexRes0 = gl.getUniformLocation(program, "u_texRes0");
    const uTexRes1 = gl.getUniformLocation(program, "u_texRes1");
    const uTime = gl.getUniformLocation(program, "u_time");
    const uMouse = gl.getUniformLocation(program, "u_mouse");
    const uDark = gl.getUniformLocation(program, "u_dark");
    const uMix = gl.getUniformLocation(program, "u_mix");
    const uReady = gl.getUniformLocation(program, "u_ready");

    const tex0 = createPlaceholderTexture(gl);
    const tex1 = createPlaceholderTexture(gl);
    if (!tex0 || !tex1) {
      setFallback(true);
      return;
    }

    let loaded0 = false;
    let loaded1 = false;
    const texDims: [number, number][] = [
      [1920, 1080],
      [1920, 1080],
    ];
    let disposed = false;

    const loadSceneTexture = (url: string, unit: number, tex: WebGLTexture, idx: 0 | 1) => {
      const img = new Image();
      img.decoding = "async";
      img.onload = () => {
        if (disposed) return;
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, 1);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
        texDims[idx] = [img.naturalWidth || 1920, img.naturalHeight || 1080];
        if (idx === 0) {
          loaded0 = true;
          setWebglReady(true);
        } else {
          loaded1 = true;
        }
      };
      img.src = url;
    };

    loadSceneTexture(SCENE_URLS[0], 0, tex0, 0);
    loadSceneTexture(SCENE_URLS[1], 1, tex1, 1);

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      const w = Math.max(1, Math.floor(window.innerWidth * dpr));
      const h = Math.max(1, Math.floor(window.innerHeight * dpr));
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }
      gl.viewport(0, 0, canvas.width, canvas.height);
    };
    resize();

    let targetMx = 0.5;
    let targetMy = 0.5;
    let smoothMx = 0.5;
    let smoothMy = 0.5;

    const onPointerMove = (e: PointerEvent) => {
      targetMx = Math.min(1, Math.max(0, e.clientX / Math.max(window.innerWidth, 1)));
      targetMy = Math.min(1, Math.max(0, 1 - e.clientY / Math.max(window.innerHeight, 1)));
    };

    const reducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    let rafId = 0;
    const start = performance.now();

    const drawFrame = (now: number) => {
      smoothMx += (targetMx - smoothMx) * 0.05;
      smoothMy += (targetMy - smoothMy) * 0.05;
      const elapsed = reducedMotion ? 0.0 : (now - start) * 0.001;

      // Smooth 3-second crossfade every 18 seconds (36s full cycle)
      let mixVal = 0.0;
      if (loaded0 && loaded1 && !reducedMotion) {
        const cycle = elapsed % 36.0;
        if (cycle < 15.0) {
          mixVal = 0.0;
        } else if (cycle < 18.0) {
          const x = (cycle - 15.0) / 3.0;
          mixVal = x * x * (3.0 - 2.0 * x);
        } else if (cycle < 33.0) {
          mixVal = 1.0;
        } else {
          const x = (cycle - 33.0) / 3.0;
          mixVal = 1.0 - x * x * (3.0 - 2.0 * x);
        }
      }

      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, tex0);
      gl.uniform1i(uTex0, 0);

      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, tex1);
      gl.uniform1i(uTex1, 1);

      gl.uniform2f(uRes, canvas.width, canvas.height);
      gl.uniform2f(uTexRes0, texDims[0][0], texDims[0][1]);
      gl.uniform2f(uTexRes1, texDims[1][0], texDims[1][1]);
      gl.uniform1f(uTime, elapsed);
      gl.uniform2f(uMouse, smoothMx, smoothMy);
      gl.uniform1f(uDark, darkRef.current ? 1.0 : 0.0);
      gl.uniform1f(uMix, mixVal);
      gl.uniform1f(uReady, loaded0 ? 1.0 : 0.0);
      gl.drawArrays(gl.TRIANGLES, 0, 6);
    };

    const loop = (now: number) => {
      if (!document.hidden && loaded0) {
        drawFrame(now);
      }
      if (!reducedMotion) {
        rafId = window.requestAnimationFrame(loop);
      }
    };

    rafId = window.requestAnimationFrame(loop);
    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onPointerMove, { passive: true });

    return () => {
      disposed = true;
      if (rafId) window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onPointerMove);
      gl.deleteTexture(tex0);
      gl.deleteTexture(tex1);
      gl.deleteBuffer(buf);
      gl.deleteProgram(program);
      gl.deleteShader(vs);
      gl.deleteShader(fs);
    };
  }, [enabled]);

  return (
    <>
      {/* Instant 4K Poster Image behind WebGL canvas for zero blank flash on first paint */}
      <img
        src={SCENE_URLS[0]}
        alt=""
        aria-hidden="true"
        className={`pointer-events-none fixed inset-0 h-full w-full object-cover transition-opacity duration-500 ${
          dark ? "brightness-50 contrast-110" : ""
        }`}
      />
      {enabled && !fallback && (
        <canvas
          ref={canvasRef}
          aria-hidden="true"
          className={`pointer-events-none fixed inset-0 h-full w-full transition-opacity duration-700 ${
            webglReady ? "opacity-100" : "opacity-0"
          }`}
        />
      )}
    </>
  );
}
