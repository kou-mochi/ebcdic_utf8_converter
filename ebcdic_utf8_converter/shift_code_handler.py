"""
ShiftCodeHandlerクラス

シフトイン/シフトアウトコードの管理を担当するクラス
"""

from .exceptions import InvalidShiftCodeError, InvalidSegmentError


class ShiftCodeHandler:
    """
    シフトイン/シフトアウトコードの管理を行うクラス
    
    EBCDIC CCSID 930では、2バイト文字の境界をシフトイン(0x0e)と
    シフトアウト(0x0f)で管理します。このクラスはそれらの検出と挿入を担当します。
    """
    
    SHIFT_IN: int = 0x0e   # 2バイト文字開始
    SHIFT_OUT: int = 0x0f  # 2バイト文字終了
    
    @staticmethod
    def detect_shift_segments(ebcdic_bytes: bytes) -> list[tuple[bool, bytes]]:
        """
        EBCDICバイト列をシフトコードで分割
        
        Args:
            ebcdic_bytes: EBCDICバイト列
            
        Returns:
            (is_double_byte, segment)のリスト
            is_double_byteがTrueの場合、そのセグメントは2バイト文字
            
        Raises:
            InvalidShiftCodeError: シフトコードが不正な場合
            InvalidSegmentError: セグメントが不正な場合
        """
        segments: list[tuple[bool, bytes]] = []
        current_segment: list[int] = []
        in_double_byte = False
        
        i = 0
        while i < len(ebcdic_bytes):
            byte = ebcdic_bytes[i]
            
            if byte == ShiftCodeHandler.SHIFT_IN:  # シフトイン: 2バイト文字開始
                # 既に2バイト文字モードの場合はエラー
                if in_double_byte:
                    raise InvalidShiftCodeError(
                        "シフトインが2バイト文字セグメント内で検出されました",
                        position=i
                    )
                
                # 現在のセグメントを保存
                if current_segment:
                    segments.append((in_double_byte, bytes(current_segment)))
                    current_segment = []
                in_double_byte = True
            
            elif byte == ShiftCodeHandler.SHIFT_OUT:  # シフトアウト: 2バイト文字終了
                # 1バイト文字モードの場合はエラー
                if not in_double_byte:
                    raise InvalidShiftCodeError(
                        "シフトアウトが1バイト文字セグメント内で検出されました",
                        position=i
                    )
                
                # 現在のセグメントを保存
                if current_segment:
                    # 2バイト文字セグメントのバイト数が奇数の場合はエラー
                    if len(current_segment) % 2 != 0:
                        raise InvalidSegmentError(
                            "2バイト文字セグメントのバイト数が奇数です",
                            segment_data=bytes(current_segment)
                        )
                    segments.append((in_double_byte, bytes(current_segment)))
                    current_segment = []
                in_double_byte = False
            
            else:
                # 通常のバイト
                current_segment.append(byte)
            
            i += 1
        
        # 最後のセグメントを追加
        if current_segment:
            # 2バイト文字モードで終了している場合はエラー
            if in_double_byte:
                raise InvalidShiftCodeError(
                    "シフトアウトが見つからずにデータが終了しました",
                    position=len(ebcdic_bytes)
                )
            segments.append((False, bytes(current_segment)))
        
        return segments
    
    @staticmethod
    def insert_shift_codes(segments: list[tuple[bool, bytes]]) -> bytes:
        """
        セグメントリストにシフトコードを挿入
        
        Args:
            segments: (is_double_byte, segment)のリスト
            
        Returns:
            シフトコード付きEBCDICバイト列
        """
        result = []
        prev_is_double_byte = False
        
        for is_double_byte, segment_data in segments:
            if is_double_byte and not prev_is_double_byte:
                # 2バイト文字セグメント開始: シフトインを挿入
                result.append(ShiftCodeHandler.SHIFT_IN)
            
            elif not is_double_byte and prev_is_double_byte:
                # 1バイト文字セグメント開始: シフトアウトを挿入
                result.append(ShiftCodeHandler.SHIFT_OUT)
            
            # セグメントデータを追加
            result.extend(segment_data)
            
            prev_is_double_byte = is_double_byte
        
        # 最後が2バイト文字セグメントの場合、シフトアウトを追加
        if prev_is_double_byte:
            result.append(ShiftCodeHandler.SHIFT_OUT)
        
        return bytes(result)
