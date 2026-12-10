import { createContext, useContext, useEffect, useState } from 'react';

export const GHAZIABAD_AREAS = ['Indirapuram', 'Loni', 'Vasundhara', 'Sanjay Nagar'];
const STORAGE_KEY = 'airquant_selected_location';

const LocationContext = createContext({
  selectedArea: 'Indirapuram',
  setSelectedArea: () => {},
});

export function LocationProvider({ children }) {
  const [selectedArea, setSelectedArea] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return GHAZIABAD_AREAS.includes(saved) ? saved : 'Indirapuram';
    } catch {
      return 'Indirapuram';
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, selectedArea);
    } catch {
      // ignore storage errors
    }
  }, [selectedArea]);

  return (
    <LocationContext.Provider value={{ selectedArea, setSelectedArea }}>
      {children}
    </LocationContext.Provider>
  );
}

export function useLocationContext() {
  return useContext(LocationContext);
}
