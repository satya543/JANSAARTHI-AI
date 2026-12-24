import { motion, useReducedMotion, useScroll, useSpring } from 'framer-motion';

const EDITORIAL_EASE = [0.22, 1, 0.36, 1];

export function ScrollProgressBar() {
  const reduced = useReducedMotion();
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, {
    stiffness: 160,
    damping: 28,
    restDelta: 0.001,
  });

  if (reduced) return null;

  return (
    <motion.div
      aria-hidden="true"
      className="fixed top-0 left-0 right-0 z-50 h-[2.5px] origin-left bg-[#405B43]"
      style={{ scaleX }}
    />
  );
}

export function PageTransition({ children, className = '' }) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      initial={reduced ? false : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: reduced ? 0 : 0.45, ease: EDITORIAL_EASE }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function RevealSection({ children, delay = 0, className = '' }) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      initial={reduced ? false : { opacity: 0, y: 28 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.14 }}
      transition={{ duration: reduced ? 0 : 0.75, delay, ease: EDITORIAL_EASE }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function ImageRevealMask({ children, delay = 0.1, className = '' }) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      initial={reduced ? false : { clipPath: 'inset(10% 0% 10% 0% round 1.5rem)', opacity: 0.5, scale: 1.04 }}
      whileInView={{ clipPath: 'inset(0% 0% 0% 0% round 1.5rem)', opacity: 1, scale: 1 }}
      viewport={{ once: true, amount: 0.2 }}
      transition={{ duration: reduced ? 0 : 0.9, delay, ease: EDITORIAL_EASE }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function StaggerGroup({ children, className = '', stagger = 0.08 }) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      initial={reduced ? false : 'hidden'}
      whileInView="visible"
      viewport={{ once: true, amount: 0.1 }}
      variants={{
        hidden: {},
        visible: {
          transition: {
            staggerChildren: reduced ? 0 : stagger,
          },
        },
      }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function StaggerItem({ children, className = '' }) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      variants={{
        hidden: { opacity: 0, y: 22 },
        visible: {
          opacity: 1,
          y: 0,
          transition: { duration: reduced ? 0 : 0.65, ease: EDITORIAL_EASE },
        },
      }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function EditorialHeadline({ lines = [], className = '' }) {
  const reduced = useReducedMotion();
  return (
    <div className={className}>
      {lines.map((line, idx) => (
        <div key={idx} className="overflow-hidden">
          <motion.span
            className="block"
            initial={reduced ? false : { y: '108%', opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{
              duration: reduced ? 0 : 0.85,
              delay: reduced ? 0 : 0.08 + idx * 0.12,
              ease: EDITORIAL_EASE,
            }}
          >
            {line}
          </motion.span>
        </div>
      ))}
    </div>
  );
}

export function InfiniteMarquee({ items = [], reverse = false, duration = '38s', renderItem }) {
  const duplicated = [...items, ...items];
  return (
    <div className="marquee-container overflow-hidden select-none" style={{ '--marquee-duration': duration }}>
      <div className={reverse ? 'animate-marquee-reverse' : 'animate-marquee'}>
        {duplicated.map((item, idx) => (
          <div key={idx} className="shrink-0">
            {renderItem(item, idx)}
          </div>
        ))}
      </div>
    </div>
  );
}
