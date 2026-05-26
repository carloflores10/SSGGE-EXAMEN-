import React, { useRef, useMemo, useEffect } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { Float, Sphere, MeshDistortMaterial, Points, PointMaterial, Torus, Stars } from '@react-three/drei';
import * as THREE from 'three';

const HolographicRing = ({ radius, speed, color, rotationX = 0, rotationY = 0 }) => {
  const ref = useRef();
  useFrame((state) => {
    if (ref.current) {
      ref.current.rotation.z = state.clock.getElapsedTime() * speed;
    }
  });

  return (
    <Torus ref={ref} args={[radius, 0.005, 16, 100]} rotation={[rotationX, rotationY, 0]}>
      <meshStandardMaterial 
        color={color} 
        emissive={color} 
        emissiveIntensity={1.5} 
        transparent 
        opacity={0.4} 
      />
    </Torus>
  );
};

const FloatingShapes = ({ theme }) => {
  return (
    <>
      {/* Núcleo Central de Energía */}
      <Float speed={2.5} rotationIntensity={1} floatIntensity={1.5}>
        <group>
          <Sphere args={[0.7, 64, 64]}>
            <MeshDistortMaterial
              color={theme.primary}
              attach="material"
              distort={0.45}
              speed={3}
              roughness={0}
              metalness={1}
              emissive={theme.primary}
              emissiveIntensity={0.8}
            />
          </Sphere>
          {/* Brillo interno pulsante */}
          <Sphere args={[0.5, 32, 32]}>
            <meshBasicMaterial color={theme.cyan} transparent opacity={0.3} />
          </Sphere>
        </group>
      </Float>

      {/* Anillos Holográficos Orbitando */}
      <HolographicRing radius={1.4} speed={0.8} color={theme.cyan} rotationX={Math.PI / 2} />
      <HolographicRing radius={1.7} speed={-0.4} color={theme.secondary} rotationX={Math.PI / 2.2} rotationY={0.6} />
      <HolographicRing radius={2.1} speed={0.3} color={theme.primary} rotationX={Math.PI / 3.5} rotationY={-0.4} />

      {/* Geometrías flotantes decorativas - Muy pocas y ligeras */}
      <Float speed={2} position={[-3.5, 2, -3]}>
        <mesh>
          <octahedronGeometry args={[0.3]} />
          <meshStandardMaterial color={theme.secondary} wireframe emissive={theme.secondary} emissiveIntensity={2} />
        </mesh>
      </Float>

      <Float speed={1.5} position={[3.5, -2, -3]}>
        <mesh>
          <tetrahedronGeometry args={[0.25]} />
          <meshStandardMaterial color={theme.cyan} wireframe emissive={theme.cyan} emissiveIntensity={2} />
        </mesh>
      </Float>
    </>
  );
};

const ReactiveParticles = ({ theme, mouse }) => {
  const count = 150;
  const points = useMemo(() => {
    const p = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      p[i * 3] = (Math.random() - 0.5) * 12;
      p[i * 3 + 1] = (Math.random() - 0.5) * 12;
      p[i * 3 + 2] = (Math.random() - 0.5) * 12;
    }
    return p;
  }, []);

  const ref = useRef();
  useFrame((state) => {
    if (ref.current) {
      ref.current.rotation.y = state.clock.getElapsedTime() * 0.02;
      // Reacción suave al ratón
      ref.current.position.x = THREE.MathUtils.lerp(ref.current.position.x, mouse.current[0] * 0.5, 0.05);
      ref.current.position.y = THREE.MathUtils.lerp(ref.current.position.y, mouse.current[1] * 0.5, 0.05);
    }
  });

  return (
    <Points ref={ref} positions={points} stride={3} frustumCulled={false}>
      <PointMaterial
        transparent
        color={theme.cyan}
        size={0.025}
        sizeAttenuation={true}
        depthWrite={false}
        opacity={0.6}
        blending={THREE.AdditiveBlending}
      />
    </Points>
  );
};

const EnergyLines = ({ theme }) => {
  const lines = useMemo(() => {
    const l = [];
    for (let i = 0; i < 4; i++) {
      const points = [];
      for (let j = 0; j < 10; j++) {
        points.push(new THREE.Vector3((Math.random() - 0.5) * 10, (Math.random() - 0.5) * 10, (Math.random() - 0.5) * 10));
      }
      l.push(new THREE.CatmullRomCurve3(points));
    }
    return l;
  }, []);

  return (
    <group opacity={0.1}>
      {lines.map((curve, i) => (
        <mesh key={i}>
          <tubeGeometry args={[curve, 20, 0.005, 8, false]} />
          <meshBasicMaterial color={theme.primary} transparent opacity={0.05} />
        </mesh>
      ))}
    </group>
  );
};

export const Scene = ({ theme, isDemoMode }) => {
  const mouse = useRef([0, 0]);
  const { camera } = useThree();

  useEffect(() => {
    const handleMouseMove = (e) => {
      mouse.current = [
        (e.clientX / window.innerWidth) * 2 - 1,
        -(e.clientY / window.innerHeight) * 2 + 1
      ];
    };
    window.addEventListener('mousemove', handleMouseMove);
    return () => window.removeEventListener('mousemove', handleMouseMove);
  }, []);

  useFrame((state) => {
    if (isDemoMode) {
      const t = state.clock.getElapsedTime();
      camera.position.x = Math.sin(t * 0.3) * 2;
      camera.position.z = 5 + Math.cos(t * 0.2) * 1.5;
      camera.lookAt(0, 0, 0);
    } else {
      // Movimiento de cámara sutil basado en ratón
      camera.position.x = THREE.MathUtils.lerp(camera.position.x, mouse.current[0] * 0.8, 0.05);
      camera.position.y = THREE.MathUtils.lerp(camera.position.y, mouse.current[1] * 0.8, 0.05);
      camera.lookAt(0, 0, 0);
    }
  });

  return (
    <>
      <color attach="background" args={[theme.background]} />
      <ambientLight intensity={0.3} />
      <pointLight position={[10, 10, 10]} intensity={1.5} color={theme.primary} />
      <pointLight position={[-10, -10, -10]} intensity={0.5} color={theme.secondary} />
      <spotLight position={[0, 5, 0]} intensity={0.5} color={theme.cyan} />
      
      <Stars radius={100} depth={50} count={1000} factor={4} saturation={0} fade speed={1} />
      
      <FloatingShapes theme={theme} />
      <ReactiveParticles theme={theme} mouse={mouse} />
      <EnergyLines theme={theme} />
    </>
  );
};
