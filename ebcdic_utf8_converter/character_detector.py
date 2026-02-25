"""
CharacterDetectorクラス

UTF-8文字の種別判定を担当するクラス
"""


class CharacterDetector:
    """
    UTF-8文字の種別判定を行うクラス
    
    UTF-8文字が1バイト文字として変換可能か、2バイト文字として変換可能かを判定します。
    """
    
    @staticmethod
    def is_single_byte_char(utf8_char: str, single_byte_table: dict[str, int]) -> bool:
        """
        UTF-8文字が1バイト文字として変換可能か判定
        
        Args:
            utf8_char: UTF-8文字
            single_byte_table: 1バイト文字変換テーブル
            
        Returns:
            1バイト文字として変換可能な場合True
        """
        return utf8_char in single_byte_table
    
    @staticmethod
    def is_double_byte_char(utf8_char: str, double_byte_table: dict[str, bytes]) -> bool:
        """
        UTF-8文字が2バイト文字として変換可能か判定
        
        Args:
            utf8_char: UTF-8文字
            double_byte_table: 2バイト文字変換テーブル
            
        Returns:
            2バイト文字として変換可能な場合True
        """
        return utf8_char in double_byte_table
