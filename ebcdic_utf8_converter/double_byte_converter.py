"""
DoubleByteConverterクラス

2バイト文字(Cp930)の変換処理を担当するコンポーネント
"""

import csv
from pathlib import Path
from typing import Dict
from .exceptions import UnmappableCharacterError, TableLoadError


class DoubleByteConverter:
    """
    2バイト文字(Cp930)の変換を行うクラス
    
    Cp930変換テーブルを読み込み、EBCDIC 2バイトとUTF-8文字の
    双方向マッピングを管理します。
    """
    
    def __init__(self, table_path: str):
        """
        2バイト文字変換器の初期化
        
        Args:
            table_path: Cp930変換テーブルのパス
            
        Raises:
            TableLoadError: テーブルファイルの読み込みに失敗した場合
        """
        self.table_path = table_path
        self.ebcdic_to_utf8_map: Dict[bytes, str] = {}
        self.utf8_to_ebcdic_map: Dict[str, bytes] = {}
        self._load_table()
    
    def _load_table(self) -> None:
        """
        Cp930変換テーブルを読み込み、双方向マッピングを構築
        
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
                reader = csv.reader(f)
                rows = list(reader)
            
            if len(rows) < 3:
                raise TableLoadError(
                    "変換テーブルファイルの形式が不正です(行数が不足)",
                    file_path=self.table_path
                )
            
            # 1行目: 列番号(10進数)
            # 2行目: 列番号(16進数)
            # 3行目以降: データ行
            
            # 2行目から列番号(16進数)を取得
            col_headers = rows[1][2:]  # 最初の2列はスキップ
            
            # 3行目以降のデータ行を処理
            for row in rows[2:]:
                if len(row) < 3:
                    continue  # 空行をスキップ
                
                # 最初の列は行番号(10進数)、2列目は行番号(16進数)
                row_header_hex = row[1].strip()
                
                if not row_header_hex:
                    continue
                
                # 行番号を16進数として解析
                try:
                    row_byte = int(row_header_hex, 16)
                except ValueError:
                    continue  # 行ヘッダーが不正な場合はスキップ
                
                # 各列のデータを処理
                for col_idx, cell in enumerate(row[2:]):
                    cell = cell.strip()
                    
                    # 空セルまたは全角スペースのみのセルはスキップ
                    if not cell or cell == '　':
                        continue
                    
                    # 列番号を16進数として解析
                    if col_idx >= len(col_headers):
                        continue
                    
                    col_header = col_headers[col_idx].strip()
                    if not col_header:
                        continue
                    
                    try:
                        col_byte = int(col_header, 16)
                    except ValueError:
                        continue
                    
                    # EBCDIC 2バイト値を構築
                    ebcdic_bytes = bytes([row_byte, col_byte])
                    
                    # マッピングを追加
                    self.ebcdic_to_utf8_map[ebcdic_bytes] = cell
                    
                    # 双方向マッピングの一意性チェック
                    if cell in self.utf8_to_ebcdic_map:
                        # 同じUTF-8文字が複数のEBCDICバイト列にマッピングされている
                        # 最初のマッピングを優先する
                        pass
                    else:
                        self.utf8_to_ebcdic_map[cell] = ebcdic_bytes
            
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
    
    def ebcdic_to_utf8(self, ebcdic_bytes: bytes) -> str:
        """
        EBCDIC 2バイト列をUTF-8文字に変換
        
        Args:
            ebcdic_bytes: EBCDICバイト列(2バイト単位)
            
        Returns:
            対応するUTF-8文字
            
        Raises:
            UnmappableCharacterError: マッピングが存在しない場合
        """
        if ebcdic_bytes not in self.ebcdic_to_utf8_map:
            raise UnmappableCharacterError(
                char=ebcdic_bytes.hex(),
                position=-1,  # 位置情報は呼び出し側で設定
                direction="ebcdic_to_utf8"
            )
        
        return self.ebcdic_to_utf8_map[ebcdic_bytes]
    
    def utf8_to_ebcdic(self, utf8_char: str) -> bytes:
        """
        UTF-8文字をEBCDIC 2バイト列に変換
        
        Args:
            utf8_char: UTF-8文字(1文字)
            
        Returns:
            対応するEBCDICバイト列(2バイト)
            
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
