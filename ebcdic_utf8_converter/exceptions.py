"""
EBCDIC-UTF8変換ライブラリのカスタム例外クラス

このモジュールは、変換処理中に発生する可能性のある
すべてのカスタム例外を定義します。
"""


class ConversionError(Exception):
    """変換エラーの基底クラス"""
    pass


class UnmappableCharacterError(ConversionError):
    """
    変換不可能な文字が検出された場合に発生する例外
    
    この例外は、入力データに変換テーブルに存在しない文字が
    含まれている場合に発生します。
    """
    
    def __init__(self, char: str | int, position: int, direction: str):
        """
        Args:
            char: 変換不可能な文字またはバイト値
            position: 入力データ内の位置
            direction: 変換方向 ("ebcdic_to_utf8" または "utf8_to_ebcdic")
        """
        self.char = char
        self.position = position
        self.direction = direction
        
        if isinstance(char, int):
            char_repr = f"0x{char:02x}"
        else:
            char_repr = repr(char)
        
        message = f"変換不可能な文字が位置{position}で検出されました: {char_repr} (方向: {direction})"
        super().__init__(message)


class InvalidShiftCodeError(ConversionError):
    """
    シフトコードが正しく対応していない場合に発生する例外
    
    この例外は、シフトイン(0x0e)とシフトアウト(0x0f)が
    正しく対応していない場合に発生します。
    """
    
    def __init__(self, message: str, position: int | None = None):
        """
        Args:
            message: エラーメッセージ
            position: エラーが検出された位置(オプション)
        """
        self.position = position
        if position is not None:
            message = f"{message} (位置: {position})"
        super().__init__(message)


class InvalidSegmentError(ConversionError):
    """
    セグメントが不正な場合に発生する例外
    
    この例外は、2バイト文字セグメントのバイト数が奇数である場合など、
    セグメントの構造が不正な場合に発生します。
    """
    
    def __init__(self, message: str, segment_data: bytes | None = None):
        """
        Args:
            message: エラーメッセージ
            segment_data: 不正なセグメントのデータ(オプション)
        """
        self.segment_data = segment_data
        if segment_data is not None:
            message = f"{message} (セグメント長: {len(segment_data)}バイト)"
        super().__init__(message)


class TableLoadError(ConversionError):
    """
    変換テーブルの読み込みに失敗した場合に発生する例外
    
    この例外は、変換テーブルファイルが存在しない、
    または形式が不正な場合に発生します。
    """
    
    def __init__(self, message: str, file_path: str | None = None):
        """
        Args:
            message: エラーメッセージ
            file_path: テーブルファイルのパス(オプション)
        """
        self.file_path = file_path
        if file_path is not None:
            message = f"{message}: {file_path}"
        super().__init__(message)
