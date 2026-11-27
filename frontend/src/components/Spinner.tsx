// RNF04 (Disponibilidad) — indicador de carga usado en cada vista mientras se
// espera una respuesta del backend/IA, para evitar pantallas en blanco.
export function Spinner({ dark = false }: { dark?: boolean }) {
  return <span className={`dm-spinner${dark ? " dm-spinner-dark" : ""}`} aria-label="Cargando" />;
}
