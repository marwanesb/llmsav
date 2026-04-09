/**
 * Global list of vehicle brands and manufacturer groups.
 * Used for auto-detection in customer messages across the application.
 * Import from here — do NOT duplicate in individual components.
 */
export const VEHICLE_BRANDS = [
  // Stellantis group
  'Stellantis', 'Peugeot', 'Citroën', 'Citroen', 'Opel', 'Vauxhall',
  'Fiat', 'Alfa Romeo', 'Lancia', 'Maserati', 'Jeep', 'Chrysler', 'Dodge', 'Ram',
  // Volkswagen group
  'Volkswagen', 'Audi', 'Skoda', 'SEAT', 'Cupra', 'Porsche', 'Lamborghini', 'Bentley',
  // Toyota group
  'Toyota', 'Lexus',
  // Renault group
  'Renault', 'Dacia',
  // Hyundai / Kia group
  'Hyundai', 'Kia', 'Genesis',
  // Ford group
  'Ford', 'Lincoln',
  // GM group
  'Chevrolet', 'Cadillac', 'Buick', 'GMC',
  // Other major brands
  'Honda', 'Nissan', 'Mazda', 'Mitsubishi', 'Subaru', 'Suzuki',
  'Mercedes-Benz', 'Mercedes', 'BMW', 'Mini',
  'Volvo', 'Tesla', 'Ferrari', 'Aston Martin', 'Land Rover', 'Jaguar', 'Range Rover',
];

/**
 * Pre-sorted longest-first for greedy regex matching in parseMessage().
 * e.g. "Alfa Romeo" must match before "Alfa".
 */
export const SORTED_BRANDS = [...VEHICLE_BRANDS].sort((a, b) => b.length - a.length);
