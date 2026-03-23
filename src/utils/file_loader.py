"""
File loading and handling utilities.
Supports PDF, images, and text documents.
"""

import os
from pathlib import Path
from typing import Optional, Union, Tuple
import logging

logger = logging.getLogger(__name__)


class FileLoader:
    """Loads contract files from various formats."""
    
    SUPPORTED_FORMATS = {'.pdf', '.txt', '.png', '.jpg', '.jpeg', '.tiff', '.bmp'}
    
    @staticmethod
    def is_supported(file_path: Union[str, Path]) -> bool:
        """Check if file format is supported."""
        file_ext = Path(file_path).suffix.lower()
        return file_ext in FileLoader.SUPPORTED_FORMATS
    
    @staticmethod
    def get_file_type(file_path: Union[str, Path]) -> str:
        """
        Determine file type.
        
        Returns:
            'pdf', 'text', or 'image'
        """
        file_ext = Path(file_path).suffix.lower()
        
        if file_ext == '.pdf':
            return 'pdf'
        elif file_ext == '.txt':
            return 'text'
        elif file_ext in {'.png', '.jpg', '.jpeg', '.tiff', '.bmp'}:
            return 'image'
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")
    
    @staticmethod
    def load_text_file(file_path: Union[str, Path]) -> str:
        """Load plain text file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error loading text file {file_path}: {e}")
            raise
    
    @staticmethod
    def load_pdf(file_path: Union[str, Path]) -> str:
        """
        Load PDF file using pdfplumber.
        Requires: pip install pdfplumber
        """
        try:
            import pdfplumber
        except ImportError:
            raise ImportError(
                "pdfplumber is required to load PDF files. "
                "Install it with: pip install pdfplumber"
            )
        
        try:
            text = ""
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() or ""
            return text
        except Exception as e:
            logger.error(f"Error loading PDF file {file_path}: {e}")
            raise
    
    @staticmethod
    def load_image(file_path: Union[str, Path]) -> bytes:
        """Load image file as bytes."""
        try:
            with open(file_path, 'rb') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error loading image file {file_path}: {e}")
            raise
    
    @staticmethod
    def load_file(
        file_path: Union[str, Path],
        return_type: str = 'text'
    ) -> Union[str, bytes]:
        """
        Load any supported file type.
        
        Args:
            file_path: Path to the file
            return_type: 'text' or 'bytes'
            
        Returns:
            File contents as string or bytes
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not FileLoader.is_supported(file_path):
            raise ValueError(
                f"Unsupported file format. Supported: {FileLoader.SUPPORTED_FORMATS}"
            )
        
        file_type = FileLoader.get_file_type(file_path)
        
        try:
            if file_type == 'text':
                return FileLoader.load_text_file(file_path)
            elif file_type == 'pdf':
                return FileLoader.load_pdf(file_path)
            elif file_type == 'image':
                if return_type == 'bytes':
                    return FileLoader.load_image(file_path)
                else:
                    # Would need OCR to convert to text
                    raise ValueError(
                        "Use OCR engine to convert image to text"
                    )
        except Exception as e:
            logger.error(f"Error loading file {file_path}: {e}")
            raise


class ContractFileManager:
    """Manage contract files in the system."""
    
    def __init__(self, data_dir: Union[str, Path]):
        """Initialize file manager with data directory."""
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw_contracts"
        self.processed_dir = self.data_dir / "processed_data"
        
        # Create directories if they don't exist
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
    
    def save_contract(
        self,
        file_path: Union[str, Path],
        destination: str = 'raw'
    ) -> Path:
        """
        Copy contract file to the managed directory.
        
        Args:
            file_path: Source file path
            destination: 'raw' or 'processed'
            
        Returns:
            Path to saved file
        """
        import shutil
        
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Source file not found: {file_path}")
        
        if destination == 'raw':
            dest_dir = self.raw_dir
        elif destination == 'processed':
            dest_dir = self.processed_dir
        else:
            raise ValueError("destination must be 'raw' or 'processed'")
        
        dest_path = dest_dir / file_path.name
        shutil.copy2(file_path, dest_path)
        logger.info(f"Saved contract to {dest_path}")
        
        return dest_path
    
    def get_raw_contracts(self) -> list:
        """Get all raw contract files."""
        contracts = []
        for ext in FileLoader.SUPPORTED_FORMATS:
            contracts.extend(self.raw_dir.glob(f"*{ext}"))
        return sorted(contracts)
    
    def get_processed_contracts(self) -> list:
        """Get all processed contract files."""
        files = []
        for ext in {'.json', '.jsonl'}:
            files.extend(self.processed_dir.glob(f"*{ext}"))
        return sorted(files)
    
    def delete_contract(self, file_name: str, directory: str = 'raw') -> None:
        """Delete a contract file."""
        if directory == 'raw':
            file_path = self.raw_dir / file_name
        elif directory == 'processed':
            file_path = self.processed_dir / file_name
        else:
            raise ValueError("directory must be 'raw' or 'processed'")
        
        if file_path.exists():
            file_path.unlink()
            logger.info(f"Deleted file {file_path}")
        else:
            logger.warning(f"File not found: {file_path}")
