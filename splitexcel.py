import pandas as pd
import os
from pathlib import Path

def export_sheets_to_csv(excel_file_path: str, output_directory: str = None) -> None:
    """
    Reads an Excel file and exports each sheet to a separate CSV file.

    Args:
        excel_file_path (str): The path to the source Excel file (.xlsx).
        output_directory (str, optional): The directory to save the CSV files. 
                                          Defaults to a folder named after the Excel file.
    """
    # Verify file exists
    file_path = Path(excel_file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"The file {excel_file_path} was not found.")

    # Determine output directory
    if output_directory is None:
        output_directory = file_path.stem
    
    output_path = Path(output_directory)
    output_path.mkdir(parents=True, exist_ok=True)

    print(f"Processing: {file_path.name}")
    print(f"Output Directory: {output_path.absolute()}")

    try:
        # Read the Excel file - getting a dictionary of DataFrames
        xls = pd.ExcelFile(file_path)
        
        # Iterate through sheet names
        for sheet_name in xls.sheet_names:
            df = pd.read_excel(xls, sheet_name=sheet_name)
            
            # Construct CSV filename: sheetname.csv
            csv_filename = f"{sheet_name}.csv"
            csv_path = output_path / csv_filename
            
            # Export to CSV
            df.to_csv(csv_path, index=False)
            print(f"  - Exported: {csv_filename}")
            
        print("Export complete.")

    except Exception as e:
        print(f"An error occurred during export: {e}")

if __name__ == "__main__":
    # Example usage:
    # Replace 'kill_tony_database.xlsx' with your actual file path
    target_file = 'kill_tony_database.xlsx' 
    
    # Create a dummy file for demonstration if it doesn't exist in this environment
    if not os.path.exists(target_file):
        print(f"Note: '{target_file}' not found in current environment. Creating dummy data for demonstration...")
        with pd.ExcelWriter(target_file) as writer:
            pd.DataFrame({'A': [1, 2], 'B': [3, 4]}).to_excel(writer, sheet_name='Episodes', index=False)
            pd.DataFrame({'Name': ['Alice', 'Bob']}).to_excel(writer, sheet_name='People', index=False)

    export_sheets_to_csv(target_file)