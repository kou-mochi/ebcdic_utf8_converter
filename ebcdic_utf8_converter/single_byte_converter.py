"""
SingleByteConverterクラス

1バイト文字(Cp290)の変換処理を担当するコンポーネント
"""

from pathlib import Path
from typing import Dict
from .exceptions import UnmappableCharacterError, TableLoadError


class SingleByteConverter:
    """
    1バイト文字(Cp290)の変換を行うクラス
    
    Cp290変換テーブルを読み込み、EBCDIC 1バイトとUTF-8文字の
    双方向マッピングを管理します。
    """
    
    def __init__(self, table_path: str):
        """
        1バイト文字変換器の初期化
        
        Args:
            table_path: Cp290変換テーブルのパス
            
        Raises:
            TableLoadError: テーブルファイルの読み込みに失敗した場合
        """
        self.table_path = table_path
        self.ebcdic_to_utf8_map: Dict[int, str] = {}
        self.utf8_to_ebcdic_map: Dict[str, int] = {}
        self._load_table()
    
    def _load_table(self) -> None:
        """
        Cp290変換テーブルを読み込み、双方向マッピングを構築
        
        Raises:
            TableLoadError: テーブルファイルが存在しない、または形式が不正な場合
        """
        table_file = Path(self.table_path)
        
        # ファイルの存在チェック
        if not table_file.exists():
            raise TableLoadError(
                "変換テーブルファイルが見つかりません",
                file_path=self.table_path
            )
        
        try:
            with open(table_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            if len(lines) < 2:
                raise TableLoadError(
                    "変換テーブルファイルの形式が不正です(行数が不足)",
                    file_path=self.table_path
                )
            
            # 1行目はヘッダー(列番号: 0-F)なのでスキップ
            # 2行目以降がデータ行
            for line in lines[1:]:
                # タブで分割
                parts = line.rstrip('\n').split('\t')
                
                if len(parts) < 2:
                    continue  # 空行をスキップ
                
                # 最初の列は行番号(0-F)
                row_header = parts[0].strip()
                
                # 行番号を16進数として解析
                try:
                    row_value = int(row_header, 16)
                except ValueError:
                    continue  # 行ヘッダーが不正な場合はスキップ
                
                # 各列のデータを処理
                for col_idx, cell in enumerate(parts[1:], start=0):
                    cell = cell.strip()
                    
                    # 空セルはスキップ
                    if not cell:
                        continue
                    
                    # 制御文字名のフィルタリング
                    # 以下の制御文字名は除外する（実際の文字として使用されない）
                    control_chars = {
                        'NUL', 'SOH', 'STX', 'ETX', 'SEL', 'HT', 'RNL', 'DEL', 'GE', 'SPS',
                        'RPT', 'VT', 'FF', 'CR', 'SO/LS1', 'SI/LS0',
                        'DLE', 'DC1', 'DC2', 'DC3', 'DC4', 'RES/ENP', 'NL', 'BS', 'POC', 'CAN',
                        'EM', 'UBS', 'CU1', 'IFS', 'IGS', 'IRS', 'IUS/ITB',
                        'DS', 'SOS', 'FS', 'WUS', 'BYP/INP', 'LF', 'ETB', 'ESC', 'SA', 'SFE',
                        'SM/SW', 'CSP', 'MFA', 'ENQ', 'ACK', 'BEL',
                        'SYN', 'IR', 'PP', 'TRN', 'NBS', 'EOT', 'SBS', 'IT', 'RFF', 'CU3',
                        'NAK', 'SUB', 'EO'
                    }
                    
                    if cell in control_chars:
                        continue
                    
                    # 特殊な制御文字名を実際の文字に変換
                    char_mapping = {
                        'SP': ' ',  # スペース
                    }
                    
                    actual_char = char_mapping.get(cell, cell)
                    
                    # EBCDICバイト値を計算: 行番号 * 16 + 列番号
                    ebcdic_byte = row_value * 16 + col_idx
                    
                    # マッピングを追加
                    self.ebcdic_to_utf8_map[ebcdic_byte] = actual_char
                    
                    # 双方向マッピングの一意性チェック
                    if actual_char in self.utf8_to_ebcdic_map:
                        # 同じUTF-8文字が複数のEBCDICバイトにマッピングされている
                        # 最初のマッピングを優先する
                        pass
                    else:
                        self.utf8_to_ebcdic_map[actual_char] = ebcdic_byte
            
            # マッピングが空でないことを確認
            if not self.ebcdic_to_utf8_map:
                raise TableLoadError(
                    "変換テーブルが空です",
                    file_path=self.table_path
                )
        
        except (IOError, OSError) as e:
            raise TableLoadError(
                f"変換テーブルファイルの読み込みに失敗しました: {e}",
                file_path=self.table_path
            )
        except Exception as e:
            raise TableLoadError(
                f"変換テーブルの解析に失敗しました: {e}",
                file_path=self.table_path
            )
    
    def ebcdic_to_utf8(self, ebcdic_byte: int) -> str:
        """
        EBCDIC 1バイトをUTF-8文字に変換
        
        Args:
            ebcdic_byte: EBCDICバイト値(0x00-0xFF)
            
        Returns:
            対応するUTF-8文字
            
        Raises:
            UnmappableCharacterError: マッピングが存在しない場合
        """
        if ebcdic_byte not in self.ebcdic_to_utf8_map:
            raise UnmappableCharacterError(
                char=ebcdic_byte,
                position=-1,  # 位置情報は呼び出し側で設定
                direction="ebcdic_to_utf8"
            )
        
        return self.ebcdic_to_utf8_map[ebcdic_byte]
    
    def utf8_to_ebcdic(self, utf8_char: str) -> int:
        """
        UTF-8文字をEBCDIC 1バイトに変換
        
        Args:
            utf8_char: UTF-8文字(1文字)
            
        Returns:
            対応するEBCDICバイト値
            
        Raises:
            UnmappableCharacterError: マッピングが存在しない場合
        """
        if utf8_char not in self.utf8_to_ebcdic_map:
            raise UnmappableCharacterError(
                char=utf8_char,
                position=-1,  # 位置情報は呼び出し側で設定
                direction="utf8_to_ebcdic"
            )
        
        return self.utf8_to_ebcdic_map[utf8_char]
