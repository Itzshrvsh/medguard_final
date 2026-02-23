
import pandas as pd
import os
from typing import Dict, Any, List, Optional

class MedDataLoader:
    _instance = None
    _data = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MedDataLoader, cls).__new__(cls)
            cls._instance._load_data()
        return cls._instance

    def _load_data(self):
        """
        Loads the CSV data into memory. 
        Assuming the CSV is at project root or backend/data.
        Adjust path as needed.
        """
        # distinct possible paths
        possible_paths = [
            os.path.join(os.path.dirname(__file__), '../../medicine_dataset.csv'), # relative to backend/data/
            os.path.join(os.getcwd(), 'medicine_dataset.csv'),
            os.path.join(os.getcwd(), '../medicine_dataset.csv'), # if in backend/
            '/Users/itzshrvsh/Desktop/projects/MedGuard/medicine_dataset.csv'
        ]
        
        csv_path = None
        for path in possible_paths:
            if os.path.exists(path):
                csv_path = path
                break
        
        if csv_path:
            try:
                # Load only necessary columns to save memory if needed, 
                # but for now loading all relevant ones.
                # The file is ~89MB, pandas can handle this easily in memory.
                self._data = pd.read_csv(csv_path)
                # Create a lowercase name column for faster case-insensitive matching
                self._data['name_lower'] = self._data['name'].str.lower().str.strip()
                print(f"Loaded {len(self._data)} records from {csv_path}")
            except Exception as e:
                print(f"Error loading CSV: {e}")
                self._data = pd.DataFrame()
        else:
            print("medicine_dataset.csv not found.")
            self._data = pd.DataFrame()

    def get_drug_details(self, drug_name: str) -> Optional[Dict[str, Any]]:
        """
        Searches for a drug by name (exact or substring match) and returns details.
        Prioritizes exact match.
        """
        if self._data.empty:
            return None
            
        drug_name_clean = drug_name.lower().strip()
        
        # 1. Exact Match
        match = self._data[self._data['name_lower'] == drug_name_clean]
        
        # 2. Startswith Match
        if match.empty:
             match = self._data[self._data['name_lower'].str.startswith(drug_name_clean)]
             
        # 3. Contains Match (Broadest)
        if match.empty:
            match = self._data[self._data['name_lower'].str.contains(drug_name_clean, regex=False)]
            
        if not match.empty:
            # Return the first result as a dictionary
            record = match.iloc[0].to_dict()
            # Clean up NaN values
            return {k: v for k, v in record.items() if pd.notna(v)}
            
        return None

    def get_drug_class(self, drug_name: str) -> Dict[str, str]:
        """
        Returns chemical and therapeutic classes for a drug.
        """
        details = self.get_drug_details(drug_name)
        if details:
            return {
                "chemical_class": details.get("Chemical Class", "Unknown"),
                "therapeutic_class": details.get("Therapeutic Class", "Unknown"),
                "action_class": details.get("Action Class", "Unknown")
            }
        return {"chemical_class": "Unknown", "therapeutic_class": "Unknown", "action_class": "Unknown"}

# Global instance
loader = MedDataLoader()
