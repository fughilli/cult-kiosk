// Vertex shader program
const vsSource = `
    attribute vec4 aVertexPosition;
    void main() {
        gl_Position = aVertexPosition;
    }
`;

// Fragment shader program
const fsSource = `
    precision mediump float;
    uniform float uTime;
    uniform vec2 uResolution;
    void main() {
        // Gradient from blue to black
        float gradient = gl_FragCoord.y / uResolution.y;
        vec3 color = mix(vec3(0, 0, 1), vec3(0, 0, 0), gradient);

        // Scanline effect
        float line = sin(gl_FragCoord.y * 0.05 + uTime) * 0.5 + 0.5;
        color *= line;

        gl_FragColor = vec4(color, 1.0);
    }
`;

function initWebGL(canvas) {
  const gl = canvas.getContext("webgl");
  if (!gl) {
    alert("Unable to initialize WebGL. Your browser may not support it.");
    return;
  }

  // Shader setup
  const vertexShader = loadShader(gl, gl.VERTEX_SHADER, vsSource);
  const fragmentShader = loadShader(gl, gl.FRAGMENT_SHADER, fsSource);

  // Create shader program
  const shaderProgram = gl.createProgram();
  gl.attachShader(shaderProgram, vertexShader);
  gl.attachShader(shaderProgram, fragmentShader);
  gl.linkProgram(shaderProgram);

  if (!gl.getProgramParameter(shaderProgram, gl.LINK_STATUS)) {
    alert(
      "Unable to initialize the shader program: " +
        gl.getProgramInfoLog(shaderProgram),
    );
    return null;
  }

  // Set up vertex buffer
  const vertices = [1.0, 1.0, -1.0, 1.0, 1.0, -1.0, -1.0, -1.0];

  const vertexBuffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(vertices), gl.STATIC_DRAW);

  const aVertexPosition = gl.getAttribLocation(
    shaderProgram,
    "aVertexPosition",
  );
  gl.vertexAttribPointer(aVertexPosition, 2, gl.FLOAT, false, 0, 0);
  gl.enableVertexAttribArray(aVertexPosition);

  gl.useProgram(shaderProgram);

  // Set the resolution uniform
  const resolutionUniformLocation = gl.getUniformLocation(
    shaderProgram,
    "uResolution",
  );
  gl.uniform2f(resolutionUniformLocation, gl.canvas.width, gl.canvas.height);

  // Time uniform
  const timeUniformLocation = gl.getUniformLocation(shaderProgram, "uTime");
  let startTime = Date.now();

  // Render loop
  function render() {
    gl.uniform1f(timeUniformLocation, (Date.now() - startTime) / 1000.0);

    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);

    requestAnimationFrame(render);
  }
  render();

  return gl;
}

function loadShader(gl, type, source) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    alert(
      "An error occurred compiling the shaders: " + gl.getShaderInfoLog(shader),
    );
    gl.deleteShader(shader);
    return null;
  }
  return shader;
}

// Initialize WebGL on a canvas element with id 'glCanvas'
document.addEventListener("DOMContentLoaded", () => {
  const canvas = document.getElementById("glCanvas");
  initWebGL(canvas);
});
