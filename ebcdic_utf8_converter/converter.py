"""
EbcdicUtf8Converterクラス

EBCDIC(CCSID 930)とUTF-8の相互変換を統括するメインクラス
"""

import os
from pathlib import Path
from .single_byte_converter import SingleByteConverter
from .double_byte_converter import DoubleByteConverter
from .shift_code_handler import ShiftCodeHandler
from .character_detector import CharacterDetector
from .exceptions import TableLoadError


class EbcdicUtf8Converter:
    """
    EBCDIC(CCSID 930)とUTF-8の相互変換を行うメインクラス
    
    このクラスは、1バイト文字(Cp290)と2バイト文字(Cp930)の混在をサポートし、
    シフトイン/シフトアウトコードを適切に処理します。
    """
    
    def __init__(
        self,
        single_byte_table_path: str | None = None,
        double_byte_table_path: str | None = None,
        error_handler: str = "strict"
    ):
        """
        変換器の初期化
        
        Args:
            single_byte_table_path: 1バイト文字変換テーブルのパス（Noneの場合はパッケージ内のデフォルトファイルを使用）
            double_byte_table_path: 2バイト文字変換テーブルのパス（Noneの場合はパッケージ内のデフォルトファイルを使用）
            error_handler: エラーハンドリング方式 ("strict", "ignore", "replace")
        
        Raises:
            TableLoadError: 変換テーブルの読み込みに失敗した場合
            ValueError: error_handlerが不正な値の場合
        """
        # エラーハンドラーの検証
        valid_handlers = {"strict", "ignore", "replace"}
        if error_handler not in valid_handlers:
            raise ValueError(
                f"error_handlerは {valid_handlers} のいずれかである必要があります。"
                f"指定された値: {error_handler}"
            )
        
        self.error_handler = error_handler
        
        # デフォルトのテーブルパスを設定（パッケージ内のファイルを使用）
        if single_byte_table_path is None:
            package_dir = Path(__file__).parent
            single_byte_table_path = str(package_dir / "Cp290-utf8.txt")
        
        if double_byte_table_path is None:
            package_dir = Path(__file__).parent
            double_byte_table_path = str(package_dir / "Cp930-UTF8.csv")
        
        # 各サブコンポーネントの初期化
        try:
            self.single_byte_converter = SingleByteConverter(single_byte_table_path)
            self.double_byte_converter = DoubleByteConverter(double_byte_table_path)
        except TableLoadError:
            # 変換テーブルの読み込みエラーはそのまま再送出
            raise
        
        # ShiftCodeHandlerとCharacterDetectorは静的メソッドのみなので
        # インスタンス化は不要だが、明示的に参照を保持
        self.shift_code_handler = ShiftCodeHandler
        self.character_detector = CharacterDetector
    
    def ebcdic_to_utf8(self, ebcdic_bytes: bytes) -> str:
        """
        EBCDICバイト列をUTF-8文字列に変換
        
        Args:
            ebcdic_bytes: EBCDIC形式のバイト列
            
        Returns:
            UTF-8文字列
            
        Raises:
            UnmappableCharacterError: 変換不可能な文字が含まれる場合(strictモード時)
            InvalidShiftCodeError: シフトコードが不正な場合
            InvalidSegmentError: セグメントが不正な場合
        """
        # ステップ1: シフトコードでセグメント分割
        segments = self.shift_code_handler.detect_shift_segments(ebcdic_bytes)
        
        # ステップ2: 各セグメントを変換
        result_parts = []
        for is_double_byte, segment_data in segments:
            if is_double_byte:
                # 2バイト文字として変換
                utf8_part = self._convert_double_byte_segment(segment_data)
            else:
                # 1バイト文字として変換
                utf8_part = self._convert_single_byte_segment(segment_data)
            
            result_parts.append(utf8_part)
        
        # ステップ3: 結果を結合
        result = "".join(result_parts)
        
        return result
    
    def _convert_single_byte_segment(self, segment_data: bytes) -> str:
        """
        1バイト文字セグメントをUTF-8文字列に変換
        
        Args:
            segment_data: 1バイト文字セグメントのバイト列
            
        Returns:
            UTF-8文字列
        """
        result_chars = []
        
        for i, byte in enumerate(segment_data):
            try:
                utf8_char = self.single_byte_converter.ebcdic_to_utf8(byte)
                result_chars.append(utf8_char)
            except Exception:
                # エラーハンドリング
                if self.error_handler == "strict":
                    # 例外を再送出(位置情報を更新)
                    from .exceptions import UnmappableCharacterError
                    raise UnmappableCharacterError(
                        char=byte,
                        position=i,
                        direction="ebcdic_to_utf8"
                    )
                elif self.error_handler == "ignore":
                    # 該当バイトをスキップ
                    continue
                elif self.error_handler == "replace":
                    # 置換文字を使用
                    result_chars.append("?")
        
        return "".join(result_chars)
    
    def _convert_double_byte_segment(self, segment_data: bytes) -> str:
        """
        2バイト文字セグメントをUTF-8文字列に変換
        
        Args:
            segment_data: 2バイト文字セグメントのバイト列
            
        Returns:
            UTF-8文字列
        """
        result_chars = []
        
        # 2バイトずつ処理
        for i in range(0, len(segment_data), 2):
            ebcdic_bytes = segment_data[i:i+2]
            
            try:
                utf8_char = self.double_byte_converter.ebcdic_to_utf8(ebcdic_bytes)
                result_chars.append(utf8_char)
            except Exception:
                # エラーハンドリング
                if self.error_handler == "strict":
                    # 例外を再送出(位置情報を更新)
                    from .exceptions import UnmappableCharacterError
                    raise UnmappableCharacterError(
                        char=ebcdic_bytes.hex(),
                        position=i,
                        direction="ebcdic_to_utf8"
                    )
                elif self.error_handler == "ignore":
                    # 該当バイトをスキップ
                    continue
                elif self.error_handler == "replace":
                    # 置換文字を使用
                    result_chars.append("?")
        
        return "".join(result_chars)
    
    def utf8_to_ebcdic(self, utf8_string: str) -> bytes:
        """
        UTF-8文字列をEBCDICバイト列に変換
        
        Args:
            utf8_string: UTF-8文字列
            
        Returns:
            EBCDIC形式のバイト列
            
        Raises:
            UnmappableCharacterError: 変換不可能な文字が含まれる場合(strictモード時)
        """
        # ステップ1: 文字ごとに変換とセグメント化
        segments: list[tuple[bool, bytes]] = []
        current_segment: list[int] = []
        current_is_double_byte: bool | None = None
        
        for position, char in enumerate(utf8_string):
            # 文字種別を判定
            is_single = self.character_detector.is_single_byte_char(
                char, 
                self.single_byte_converter.utf8_to_ebcdic_map
            )
            is_double = self.character_detector.is_double_byte_char(
                char, 
                self.double_byte_converter.utf8_to_ebcdic_map
            )
            
            # 変換可能性チェック
            if not is_single and not is_double:
                # 変換不可能な文字
                if self.error_handler == "strict":
                    from .exceptions import UnmappableCharacterError
                    raise UnmappableCharacterError(
                        char=char,
                        position=position,
                        direction="utf8_to_ebcdic"
                    )
                elif self.error_handler == "ignore":
                    # 該当文字をスキップ
                    continue
                elif self.error_handler == "replace":
                    # 置換文字を使用(1バイト文字として扱う)
                    is_single = True
                    is_double = False
            
            # 優先順位: 1バイト文字を優先(両方で変換可能な場合)
            is_double_byte = is_double and not is_single
            
            # セグメント境界チェック
            if current_is_double_byte is not None and current_is_double_byte != is_double_byte:
                # セグメント境界: 現在のセグメントを保存
                segments.append((current_is_double_byte, bytes(current_segment)))
                current_segment = []
            
            # 文字を変換
            try:
                if is_double_byte:
                    ebcdic_bytes = self.double_byte_converter.utf8_to_ebcdic(char)
                    current_segment.extend(ebcdic_bytes)
                else:
                    if self.error_handler == "replace" and not is_single:
                        # 置換文字を使用
                        ebcdic_byte = ord('?')  # ASCIIの'?'をそのまま使用
                        # Cp290テーブルで'?'のEBCDICコードを取得
                        if '?' in self.single_byte_converter.utf8_to_ebcdic_map:
                            ebcdic_byte = self.single_byte_converter.utf8_to_ebcdic_map['?']
                        else:
                            ebcdic_byte = 0x6f  # デフォルトの置換文字
                    else:
                        ebcdic_byte = self.single_byte_converter.utf8_to_ebcdic(char)
                    current_segment.append(ebcdic_byte)
            except Exception:
                # 予期しないエラー(通常は発生しないはず)
                if self.error_handler == "strict":
                    raise
                elif self.error_handler == "ignore":
                    continue
                elif self.error_handler == "replace":
                    # 置換文字を使用
                    if '?' in self.single_byte_converter.utf8_to_ebcdic_map:
                        ebcdic_byte = self.single_byte_converter.utf8_to_ebcdic_map['?']
                    else:
                        ebcdic_byte = 0x6f
                    current_segment.append(ebcdic_byte)
            
            current_is_double_byte = is_double_byte
        
        # 最後のセグメントを追加
        if current_segment and current_is_double_byte is not None:
            segments.append((current_is_double_byte, bytes(current_segment)))
        
        # ステップ2: シフトコードを挿入
        result = self.shift_code_handler.insert_shift_codes(segments)
        
        return result
