'use client';

import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { Compass, Eye, EyeOff, RotateCcw, Sun, Train, X } from 'lucide-react';
import { TOWN_PRESETS, type RenderMode, type TownId } from '@/lib/reportData';
import { buildTownScene, type BuildingMetadata, type BuiltTownScene } from '@/lib/townSceneBuilder';

// Pre-allocated scratch vectors to keep render loop allocation-free
const _transitPos = new THREE.Vector3();
const _transitNext = new THREE.Vector3();
const _camTargetPos = new THREE.Vector3();
const _camTargetLook = new THREE.Vector3(0, 0.8, 0);

interface TownViewport3DProps {
  initialTown?: TownId;
  initialMode?: RenderMode;
}

export default function TownViewport3D({
  initialTown = 'brasov',
  initialMode = 'vector',
}: TownViewport3DProps) {
  const canvasMountRef = useRef<HTMLDivElement | null>(null);

  const [townId, setTownId] = useState<TownId>(initialTown);
  const [renderMode, setRenderMode] = useState<RenderMode>(initialMode);
  const [sunAzimuth, setSunAzimuth] = useState<number>(42);
  const [showTransit, setShowTransit] = useState<boolean>(true);
  const [dockCollapsed, setDockCollapsed] = useState<boolean>(false);
  const [selectedBuilding, setSelectedBuilding] = useState<BuildingMetadata | null>(null);
  const [webglError, setWebglError] = useState<string | null>(null);

  // Refs bridging React UI state into the single-mount Three.js engine
  const stateRef = useRef({
    townId: initialTown,
    renderMode: initialMode,
    sunAzimuth: 42,
    showTransit: true,
  });

  useEffect(() => {
    stateRef.current = { townId, renderMode, sunAzimuth, showTransit };
  }, [townId, renderMode, sunAzimuth, showTransit]);

  const engineRef = useRef<{
    rebuildScene: (nextTown: TownId, nextMode: RenderMode) => void;
    updateSun: (deg: number) => void;
    setTransitVisible: (visible: boolean) => void;
    resetCamera: (nextTown: TownId, nextMode: RenderMode) => void;
    nudgeRotation: (deltaAzimuth: number) => void;
  } | null>(null);

  useEffect(() => {
    const mountEl = canvasMountRef.current;
    if (!mountEl) return;

    // Detect software WebGL (SwiftShader/llvmpipe) to pace rendering cleanly without changing scene content
    const isSoftwareGl = (() => {
      try {
        const probe = document.createElement('canvas');
        const gl = probe.getContext('webgl2') || probe.getContext('webgl');
        if (!gl) return true;
        const ext = gl.getExtension('WEBGL_debug_renderer_info');
        const param = ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER;
        const gpu = String(gl.getParameter(param) || '');
        gl.getExtension('WEBGL_lose_context')?.loseContext();
        return /SwiftShader|llvmpipe|softpipe|Software|Basic Render/i.test(gpu);
      } catch {
        return true;
      }
    })();

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: !isSoftwareGl,
        powerPreference: 'high-performance',
      });
    } catch {
      queueMicrotask(() => setWebglError('WebGL context unavailable in this browser.'));
      return;
    }

    const width = mountEl.clientWidth || 960;
    const height = mountEl.clientHeight || 560;

    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;
    renderer.setPixelRatio(isSoftwareGl ? 1 : Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    renderer.shadowMap.enabled = !isSoftwareGl;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    mountEl.innerHTML = '';
    mountEl.appendChild(renderer.domElement);

    const onContextLost = (e: Event) => {
      e.preventDefault();
      setWebglError('3D graphics context was interrupted.');
    };
    const onContextRestored = () => {
      setWebglError(null);
      requestRender();
    };
    renderer.domElement.addEventListener('webglcontextlost', onContextLost);
    renderer.domElement.addEventListener('webglcontextrestored', onContextRestored);

    const scene = new THREE.Scene();
    const initialPreset = TOWN_PRESETS[stateRef.current.townId];
    scene.background = new THREE.Color(initialPreset.skyColor);
    scene.fog = new THREE.FogExp2(initialPreset.skyColor, 0.011);

    // Mandatory Studio PBR Environment Reflection
    const pmrem = new THREE.PMREMGenerator(renderer);
    const roomEnv = new RoomEnvironment();
    const envTarget = pmrem.fromScene(roomEnv, 0.04);
    scene.environment = envTarget.texture;
    roomEnv.dispose();
    pmrem.dispose();

    // Dual Cameras: Perspective (Vector/Voxel) and Orthographic (Isometric 45 deg)
    const aspect = width / height;
    const perspCam = new THREE.PerspectiveCamera(36, aspect, 0.5, 180);
    const orthoHalfH = 14.5;
    const orthoCam = new THREE.OrthographicCamera(
      -orthoHalfH * aspect,
      orthoHalfH * aspect,
      orthoHalfH,
      -orthoHalfH,
      0.5,
      180
    );

    let activeCamera: THREE.PerspectiveCamera | THREE.OrthographicCamera =
      stateRef.current.renderMode === 'isometric' ? orthoCam : perspCam;

    const placeCameraDefault = (tId: TownId, mode: RenderMode) => {
      const dist = TOWN_PRESETS[tId].cameraDistance;
      const angle = Math.PI * 0.25;
      const elev = mode === 'isometric' ? dist * 0.78 : dist * 0.62;
      const horiz = dist * 0.85;
      _camTargetPos.set(Math.cos(angle) * horiz, elev, Math.sin(angle) * horiz);

      perspCam.position.copy(_camTargetPos);
      perspCam.lookAt(_camTargetLook);

      orthoCam.position.copy(_camTargetPos);
      orthoCam.zoom = 1.05;
      orthoCam.updateProjectionMatrix();
      orthoCam.lookAt(_camTargetLook);
    };
    placeCameraDefault(stateRef.current.townId, stateRef.current.renderMode);

    let controls = new OrbitControls(activeCamera, renderer.domElement);
    const configureControls = (ctrl: OrbitControls) => {
      ctrl.enableDamping = !isSoftwareGl;
      ctrl.dampingFactor = 0.06;
      ctrl.minPolarAngle = 0.28;
      ctrl.maxPolarAngle = Math.PI * 0.44;
      ctrl.minDistance = 12;
      ctrl.maxDistance = 48;
      ctrl.minZoom = 0.65;
      ctrl.maxZoom = 2.6;
      ctrl.target.copy(_camTargetLook);
      ctrl.update();
    };
    configureControls(controls);

    // Warm/Cool Lighting Rig
    const hemiLight = new THREE.HemisphereLight('#d6e5f5', '#968776', 0.72);
    scene.add(hemiLight);

    const keyLight = new THREE.DirectionalLight('#fff2dc', 1.55);
    keyLight.castShadow = !isSoftwareGl;
    keyLight.shadow.mapSize.width = 1024;
    keyLight.shadow.mapSize.height = 1024;
    keyLight.shadow.camera.near = 2;
    keyLight.shadow.camera.far = 75;
    keyLight.shadow.camera.left = -22;
    keyLight.shadow.camera.right = 22;
    keyLight.shadow.camera.top = 22;
    keyLight.shadow.camera.bottom = -22;
    keyLight.shadow.bias = -0.0005;
    keyLight.shadow.normalBias = 0.02;
    scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight('#dbeafe', 0.45);
    rimLight.position.set(-18, 12, -16);
    scene.add(rimLight);

    const applySunAzimuth = (deg: number) => {
      const rad = (deg * Math.PI) / 180;
      keyLight.position.set(Math.cos(rad) * 24, 21, Math.sin(rad) * 24);
    };
    applySunAzimuth(stateRef.current.sunAzimuth);

    let built: BuiltTownScene | null = null;
    const disposeBuilt = (old: BuiltTownScene | null) => {
      if (!old) return;
      scene.remove(old.rootGroup);
      old.disposables.geometries.forEach((g) => g.dispose());
      old.disposables.materials.forEach((m) => m.dispose());
      old.disposables.textures.forEach((t) => t.dispose());
    };

    const maxAnisotropy = renderer.capabilities.getMaxAnisotropy();

    const mountBuiltScene = (tId: TownId, mode: RenderMode) => {
      disposeBuilt(built);
      const preset = TOWN_PRESETS[tId];
      scene.background = new THREE.Color(preset.skyColor);
      scene.fog = new THREE.FogExp2(preset.skyColor, 0.011);

      built = buildTownScene(tId, mode, maxAnisotropy);
      built.transitGroup.visible = stateRef.current.showTransit;
      scene.add(built.rootGroup);

      const nextCam = mode === 'isometric' ? orthoCam : perspCam;
      if (nextCam !== activeCamera) {
        const prevPos = activeCamera.position.clone();
        const prevTarget = controls.target.clone();
        activeCamera = nextCam;
        activeCamera.position.copy(prevPos);
        controls.dispose();
        controls = new OrbitControls(activeCamera, renderer.domElement);
        configureControls(controls);
        controls.target.copy(prevTarget);
        controls.update();
        bindControlEvents(controls);
      }

      if (!isSoftwareGl) {
        renderer.compile(scene, activeCamera);
      }
    };

    // Frame pacing & on-demand rendering
    let frameId = 0;
    let disposed = false;
    let renderBusy = false;
    let renderDirty = false;
    let transitProgress = 0;
    let lastTickMs = performance.now();

    function afterDraw(cb: () => void) {
      if (disposed) return;
      const gl = renderer.getContext() as WebGL2RenderingContext;
      if (gl && typeof gl.fenceSync === 'function') {
        const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
        gl.flush();
        const poll = () => {
          if (disposed) {
            if (sync) gl.deleteSync(sync);
            return;
          }
          const status = sync ? gl.getSyncParameter(sync, gl.SYNC_STATUS) : gl.SIGNALED;
          if (status === gl.UNSIGNALED) {
            frameId = window.setTimeout(poll, 6);
          } else {
            if (sync) gl.deleteSync(sync);
            frameId = window.setTimeout(cb, 80);
          }
        };
        frameId = window.setTimeout(poll, 6);
      } else {
        frameId = window.setTimeout(cb, 80);
      }
    }

    const updateTransitAgents = (dt: number) => {
      if (!built || !stateRef.current.showTransit) return;
      transitProgress += dt;
      for (const agent of built.transitAgents) {
        const t = (transitProgress * agent.speed + agent.offset) % 1;
        const tNext = (t + 0.015) % 1;
        agent.curve.getPointAt(t, _transitPos);
        agent.curve.getPointAt(tNext, _transitNext);
        agent.mesh.position.copy(_transitPos);
        agent.mesh.lookAt(_transitNext);
      }
    };

    function requestRender() {
      if (disposed) return;
      if (stateRef.current.showTransit) return; // continuous loop handles rendering when transit active
      if (renderBusy) {
        renderDirty = true;
        return;
      }
      renderBusy = true;
      frameId = requestAnimationFrame(() => {
        if (disposed) return;
        renderDirty = false;
        controls.update();
        renderer.render(scene, activeCamera);
        const done = () => {
          renderBusy = false;
          if (renderDirty && !disposed) requestRender();
        };
        if (isSoftwareGl) afterDraw(done);
        else done();
      });
    }

    function loopTick() {
      if (disposed || !stateRef.current.showTransit) return;
      const now = performance.now();
      const dt = Math.min(0.1, (now - lastTickMs) / 1000);
      lastTickMs = now;

      updateTransitAgents(dt);
      controls.update();
      renderer.render(scene, activeCamera);

      if (isSoftwareGl) {
        afterDraw(loopTick);
      } else {
        frameId = requestAnimationFrame(loopTick);
      }
    }

    function bindControlEvents(ctrl: OrbitControls) {
      ctrl.addEventListener('change', () => {
        if (!stateRef.current.showTransit) requestRender();
      });
    }
    bindControlEvents(controls);

    // Raycast Click Inspector (distinguishes click vs orbit drag)
    const raycaster = new THREE.Raycaster();
    const pointerNdc = new THREE.Vector2();
    let downX = 0;
    let downY = 0;

    const onPointerDown = (e: PointerEvent) => {
      downX = e.clientX;
      downY = e.clientY;
    };

    const onPointerUp = (e: PointerEvent) => {
      const distSq = Math.pow(e.clientX - downX, 2) + Math.pow(e.clientY - downY, 2);
      if (distSq > 36 || !built) return; // User was orbiting/panning

      const rect = renderer.domElement.getBoundingClientRect();
      pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      raycaster.setFromCamera(pointerNdc, activeCamera);
      const hits = raycaster.intersectObjects(built.interactables, false);
      if (hits.length > 0) {
        const hit = hits[0];
        if (hit.instanceId !== undefined && hit.object.userData.instanceMetas) {
          const meta = hit.object.userData.instanceMetas[hit.instanceId] as BuildingMetadata | undefined;
          if (meta) setSelectedBuilding(meta);
        } else if (hit.object.userData.buildingMeta) {
          setSelectedBuilding(hit.object.userData.buildingMeta as BuildingMetadata);
        }
      } else {
        setSelectedBuilding(null);
      }
    };

    renderer.domElement.addEventListener('pointerdown', onPointerDown);
    renderer.domElement.addEventListener('pointerup', onPointerUp);

    // ResizeObserver for crisp responsive viewport
    const handleResize = () => {
      if (!mountEl || disposed) return;
      const w = mountEl.clientWidth || 960;
      const h = mountEl.clientHeight || 560;
      const asp = w / h;

      perspCam.aspect = asp;
      perspCam.updateProjectionMatrix();

      orthoCam.left = -orthoHalfH * asp;
      orthoCam.right = orthoHalfH * asp;
      orthoCam.top = orthoHalfH;
      orthoCam.bottom = -orthoHalfH;
      orthoCam.updateProjectionMatrix();

      renderer.setSize(w, h);
      if (!stateRef.current.showTransit) requestRender();
    };
    const resizeObserver = new ResizeObserver(handleResize);
    resizeObserver.observe(mountEl);

    // Build initial scene
    mountBuiltScene(stateRef.current.townId, stateRef.current.renderMode);
    if (stateRef.current.showTransit) {
      lastTickMs = performance.now();
      loopTick();
    } else {
      requestRender();
    }

    engineRef.current = {
      rebuildScene: (nextTown, nextMode) => {
        setSelectedBuilding(null);
        mountBuiltScene(nextTown, nextMode);
        if (!stateRef.current.showTransit) requestRender();
      },
      updateSun: (deg) => {
        applySunAzimuth(deg);
        if (!stateRef.current.showTransit) requestRender();
      },
      setTransitVisible: (visible) => {
        if (built) built.transitGroup.visible = visible;
        cancelAnimationFrame(frameId);
        clearTimeout(frameId);
        if (visible) {
          lastTickMs = performance.now();
          loopTick();
        } else {
          requestRender();
        }
      },
      resetCamera: (nextTown, nextMode) => {
        placeCameraDefault(nextTown, nextMode);
        controls.target.copy(_camTargetLook);
        controls.update();
        if (!stateRef.current.showTransit) requestRender();
      },
      nudgeRotation: (deltaAzimuth) => {
        const offset = activeCamera.position.clone().sub(controls.target);
        offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), deltaAzimuth);
        activeCamera.position.copy(controls.target).add(offset);
        activeCamera.lookAt(controls.target);
        controls.update();
        if (!stateRef.current.showTransit) requestRender();
      },
    };

    return () => {
      disposed = true;
      cancelAnimationFrame(frameId);
      clearTimeout(frameId);
      resizeObserver.disconnect();
      renderer.domElement.removeEventListener('pointerdown', onPointerDown);
      renderer.domElement.removeEventListener('pointerup', onPointerUp);
      renderer.domElement.removeEventListener('webglcontextlost', onContextLost);
      renderer.domElement.removeEventListener('webglcontextrestored', onContextRestored);
      controls.dispose();
      disposeBuilt(built);
      envTarget.dispose();
      renderer.dispose();
    };
  }, []);

  const handleTownChange = (next: TownId) => {
    setTownId(next);
    stateRef.current.townId = next;
    engineRef.current?.rebuildScene(next, renderMode);
    engineRef.current?.resetCamera(next, renderMode);
  };

  const handleModeChange = (next: RenderMode) => {
    setRenderMode(next);
    stateRef.current.renderMode = next;
    engineRef.current?.rebuildScene(townId, next);
  };

  const handleSunChange = (deg: number) => {
    setSunAzimuth(deg);
    stateRef.current.sunAzimuth = deg;
    engineRef.current?.updateSun(deg);
  };

  const handleTransitToggle = () => {
    const next = !showTransit;
    setShowTransit(next);
    stateRef.current.showTransit = next;
    engineRef.current?.setTransitVisible(next);
  };

  const preset = TOWN_PRESETS[townId];

  return (
    <div
      data-testid="town-3d-viewport"
      data-town={townId}
      data-mode={renderMode}
      data-selected-building={selectedBuilding?.name ?? ''}
      className="relative w-full h-[460px] lg:h-[520px] rounded-xl overflow-hidden border border-[#DDD6CA] bg-[#EAE6DC]"
    >
      {/* Isolated WebGL Mount Target */}
      <div ref={canvasMountRef} className="w-full h-full cursor-grab active:cursor-grabbing" />

      {/* Fallback UI if WebGL fails */}
      {webglError && (
        <div className="absolute inset-0 flex flex-col items-center justify-center p-6 text-center bg-[#F4F0E8]">
          <p className="font-serif text-xl text-[#1C1917]">{preset.name} — 3D Viewport Unavailable</p>
          <p className="mt-2 text-sm text-[#57534E] max-w-md">{webglError}</p>
        </div>
      )}

      {/* Minimal Top-Left Context Header (No backdrop-blur, no status dots) */}
      <div className="pointer-events-none absolute top-3.5 left-3.5 right-3.5 flex flex-wrap items-start justify-between gap-2.5">
        <div className="pointer-events-auto rounded-lg bg-[#FBF9F5]/95 border border-[#DDD6CA] px-3.5 py-2 shadow-sm max-w-[calc(100%-150px)] sm:max-w-xl">
          <div className="flex items-center gap-2 text-[11px] font-mono text-[#57534E] tabular-nums truncate">
            <span>{preset.uatCode}</span>
            <span aria-hidden="true">·</span>
            <span className="truncate">{preset.elevationRangeM}</span>
          </div>
          <div className="mt-0.5 flex items-baseline gap-2.5 min-w-0">
            <h3 className="font-serif text-base sm:text-lg font-semibold text-[#1C1917] leading-tight whitespace-nowrap shrink-0">
              {preset.name}
            </h3>
            <span className="hidden sm:inline text-xs text-[#57534E] truncate">{preset.morphology}</span>
          </div>
        </div>

        {/* Rotate / Reset Quick Actions */}
        <div className="pointer-events-auto flex items-center gap-1 rounded-lg bg-[#FBF9F5]/95 border border-[#DDD6CA] p-1 shadow-sm shrink-0">
          <button
            type="button"
            onClick={() => engineRef.current?.nudgeRotation(Math.PI / 4)}
            aria-label="Rotate view 45 degrees"
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-[#1C1917] hover:bg-[#EBE6DF] rounded-md transition-colors whitespace-nowrap shrink-0"
          >
            <Compass className="w-3.5 h-3.5 text-[#1E3A8A]" />
            <span className="hidden sm:inline">Orbit 45°</span>
          </button>
          <button
            type="button"
            onClick={() => engineRef.current?.resetCamera(townId, renderMode)}
            aria-label="Reset camera view"
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-[#1C1917] hover:bg-[#EBE6DF] rounded-md transition-colors whitespace-nowrap shrink-0"
          >
            <RotateCcw className="w-3.5 h-3.5 text-[#57534E]" />
            <span className="hidden sm:inline">Reset</span>
          </button>
        </div>
      </div>

      {/* Unified Collapsible Bottom Control Stack (Inspector + Toggle + Dock never overlap) */}
      <div className="absolute bottom-3.5 left-1/2 -translate-x-1/2 w-[min(900px,94vw)] flex flex-col items-center gap-2">
        {selectedBuilding && (
          <div
            role="region"
            aria-label="Selected building metadata"
            className="w-[min(640px,100%)] rounded-lg bg-[#FBF9F5]/95 border border-[#DDD6CA] px-3.5 py-2 shadow-sm flex items-center justify-between gap-4"
          >
            <div className="min-w-0">
              <div className="flex items-center gap-2 text-[11px] font-mono text-[#57534E] tabular-nums truncate">
                <span>{selectedBuilding.district}</span>
                <span aria-hidden="true">/</span>
                <span className="truncate">{selectedBuilding.typology}</span>
              </div>
              <div className="mt-0.5 flex flex-wrap items-baseline gap-x-3 gap-y-0.5">
                <span className="font-semibold text-sm text-[#1C1917] truncate">
                  {selectedBuilding.name}
                </span>
                <span className="text-xs font-mono text-[#1E3A8A] tabular-nums">
                  H: {selectedBuilding.heightM}m · {selectedBuilding.levels} levels · Roof: {selectedBuilding.roofShape}
                </span>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setSelectedBuilding(null)}
              aria-label="Close building inspector"
              className="p-1.5 rounded-md text-[#57534E] hover:text-[#1C1917] hover:bg-[#EBE6DF] shrink-0"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        <button
          type="button"
          onClick={() => setDockCollapsed((v) => !v)}
          aria-expanded={!dockCollapsed}
          className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md bg-[#FBF9F5]/95 border border-[#DDD6CA] text-[11px] font-medium text-[#57534E] hover:text-[#1C1917] transition-colors whitespace-nowrap shrink-0"
        >
          {dockCollapsed ? <Eye className="w-3.5 h-3.5" /> : <EyeOff className="w-3.5 h-3.5" />}
          <span>{dockCollapsed ? 'Show Scene Controls' : 'Hide Controls'}</span>
        </button>

        {!dockCollapsed && (
          <div className="w-full rounded-xl bg-[#FBF9F5]/95 border border-[#DDD6CA] px-3.5 py-2.5 shadow-sm flex flex-wrap items-center justify-between gap-3">
            {/* Town Preset Switcher */}
            <div className="flex items-center gap-1 bg-[#EBE6DF] p-1 rounded-lg">
              {(Object.keys(TOWN_PRESETS) as TownId[]).map((id) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => handleTownChange(id)}
                  className={`px-2.5 py-1 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 ${
                    townId === id
                      ? 'bg-[#1C1917] text-[#FBF9F5]'
                      : 'text-[#57534E] hover:text-[#1C1917]'
                  }`}
                >
                  {TOWN_PRESETS[id].name}
                </button>
              ))}
            </div>

            {/* Render Paradigm Mode Switcher */}
            <div className="flex items-center gap-1 bg-[#EBE6DF] p-1 rounded-lg">
              {(
                [
                  { id: 'vector', label: 'Vector PBR' },
                  { id: 'voxel', label: 'Voxel 1m' },
                  { id: 'isometric', label: 'Ortho Iso' },
                ] as const
              ).map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => handleModeChange(m.id)}
                  className={`px-2.5 py-1 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 ${
                    renderMode === m.id
                      ? 'bg-[#1E3A8A] text-white'
                      : 'text-[#57534E] hover:text-[#1C1917]'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>

            {/* Sun Azimuth & Transit Controls */}
            <div className="flex items-center gap-3">
              <label className="flex items-center gap-2 text-xs text-[#57534E] whitespace-nowrap shrink-0">
                <Sun className="w-3.5 h-3.5 text-[#9A3412]" />
                <span className="sr-only">Sun azimuth</span>
                <input
                  type="range"
                  min={15}
                  max={165}
                  value={sunAzimuth}
                  onChange={(e) => handleSunChange(Number(e.target.value))}
                  aria-label="Sun azimuth angle"
                  className="w-20 accent-[#9A3412] cursor-pointer"
                />
              </label>

              <button
                type="button"
                onClick={handleTransitToggle}
                aria-pressed={showTransit}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-md border transition-colors whitespace-nowrap shrink-0 ${
                  showTransit
                    ? 'bg-[#1E3A8A] text-white border-[#1E3A8A]'
                    : 'bg-white text-[#57534E] border-[#DDD6CA] hover:text-[#1C1917]'
                }`}
              >
                <Train className="w-3.5 h-3.5" />
                <span>Transit</span>
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
