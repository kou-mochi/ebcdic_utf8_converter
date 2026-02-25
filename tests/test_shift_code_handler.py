"""
ShiftCodeHandlerクラスのユニットテスト
"""

import pytest
from ebcdic_utf8_converter.shift_code_handler import ShiftCodeHandler
from ebcdic_utf8_converter.exceptions import InvalidShiftCodeError, InvalidSegmentError


class TestDetectShiftSegments:
    """detect_shift_segments()メソッドのテスト"""
    
    def test_single_byte_only(self):
        """1バイト文字のみのバイト列"""
        ebcdic_bytes = b'\x40\x41\x42'  # スペース、A、B
        segments = ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert len(segments) == 1
        assert segments[0] == (False, b'\x40\x41\x42')
    
    def test_double_byte_only(self):
        """2バイト文字のみのバイト列"""
        ebcdic_bytes = b'\x0e\x64\x40\x65\x41\x0f'  # シフトイン + 2バイト文字2つ + シフトアウト
        segments = ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert len(segments) == 1
        assert segments[0] == (True, b'\x64\x40\x65\x41')
    
    def test_mixed_segments(self):
        """1バイト文字と2バイト文字の混在"""
        ebcdic_bytes = b'\x40\x41\x0e\x64\x40\x0f\x42\x43'
        segments = ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert len(segments) == 3
        assert segments[0] == (False, b'\x40\x41')
        assert segments[1] == (True, b'\x64\x40')
        assert segments[2] == (False, b'\x42\x43')
    
    def test_empty_bytes(self):
        """空のバイト列"""
        ebcdic_bytes = b''
        segments = ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert len(segments) == 0
    
    def test_shift_codes_only(self):
        """シフトコードのみ"""
        ebcdic_bytes = b'\x0e\x0f'
        segments = ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert len(segments) == 0
    
    def test_invalid_shift_in_in_double_byte(self):
        """2バイト文字セグメント内でシフトインが検出される"""
        ebcdic_bytes = b'\x0e\x64\x40\x0e\x65\x41\x0f'
        
        with pytest.raises(InvalidShiftCodeError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "シフトインが2バイト文字セグメント内で検出されました" in str(exc_info.value)
    
    def test_invalid_shift_out_in_single_byte(self):
        """1バイト文字セグメント内でシフトアウトが検出される"""
        ebcdic_bytes = b'\x40\x41\x0f\x42'
        
        with pytest.raises(InvalidShiftCodeError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "シフトアウトが1バイト文字セグメント内で検出されました" in str(exc_info.value)
    
    def test_missing_shift_out(self):
        """シフトアウトが見つからずにデータが終了"""
        ebcdic_bytes = b'\x0e\x64\x40\x65\x41'
        
        with pytest.raises(InvalidShiftCodeError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "シフトアウトが見つからずにデータが終了しました" in str(exc_info.value)
    
    def test_odd_length_double_byte_segment(self):
        """2バイト文字セグメントのバイト数が奇数"""
        ebcdic_bytes = b'\x0e\x64\x40\x65\x0f'  # 3バイト
        
        with pytest.raises(InvalidSegmentError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "2バイト文字セグメントのバイト数が奇数です" in str(exc_info.value)
    
    def test_shift_in_only_at_start(self):
        """
        シフトインのみで開始し、シフトアウトがない
        要件4.4: シフトインとシフトアウトが対応していない場合のエラー
        """
        ebcdic_bytes = b'\x0e\x64\x40'
        
        with pytest.raises(InvalidShiftCodeError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "シフトアウトが見つからずにデータが終了しました" in str(exc_info.value)
    
    def test_shift_out_only_at_start(self):
        """
        シフトアウトのみで開始(対応するシフトインがない)
        要件4.4: シフトインとシフトアウトが対応していない場合のエラー
        """
        ebcdic_bytes = b'\x0f\x40\x41'
        
        with pytest.raises(InvalidShiftCodeError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "シフトアウトが1バイト文字セグメント内で検出されました" in str(exc_info.value)
    
    def test_nested_shift_in(self):
        """
        ネストされたシフトイン(2バイト文字セグメント内でシフトイン)
        要件4.4: シフトインとシフトアウトが対応していない場合のエラー
        """
        ebcdic_bytes = b'\x0e\x64\x40\x0e\x65\x41\x0f'
        
        with pytest.raises(InvalidShiftCodeError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "シフトインが2バイト文字セグメント内で検出されました" in str(exc_info.value)
    
    def test_odd_length_single_byte_in_double_byte_segment(self):
        """
        2バイト文字セグメントに1バイトのみ
        要件4.5: 2バイト文字セグメントのバイト数が奇数である場合のエラー
        """
        ebcdic_bytes = b'\x0e\x64\x0f'  # 1バイトのみ
        
        with pytest.raises(InvalidSegmentError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "2バイト文字セグメントのバイト数が奇数です" in str(exc_info.value)
    
    def test_empty_double_byte_segment(self):
        """
        空の2バイト文字セグメント(シフトイン直後にシフトアウト)
        これは有効なケースとして扱われる
        """
        ebcdic_bytes = b'\x40\x0e\x0f\x41'
        segments = ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        # 空のセグメントは含まれない
        assert len(segments) == 2
        assert segments[0] == (False, b'\x40')
        assert segments[1] == (False, b'\x41')
    
    def test_multiple_shift_errors_in_sequence(self):
        """
        複数のシフトアウトが連続する場合
        要件4.4: シフトインとシフトアウトが対応していない場合のエラー
        """
        ebcdic_bytes = b'\x0e\x64\x40\x0f\x0f'
        
        with pytest.raises(InvalidShiftCodeError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "シフトアウトが1バイト文字セグメント内で検出されました" in str(exc_info.value)
    
    def test_odd_length_with_multiple_bytes(self):
        """
        2バイト文字セグメントに5バイト(奇数)
        要件4.5: 2バイト文字セグメントのバイト数が奇数である場合のエラー
        """
        ebcdic_bytes = b'\x0e\x64\x40\x65\x41\x66\x0f'  # 5バイト
        
        with pytest.raises(InvalidSegmentError) as exc_info:
            ShiftCodeHandler.detect_shift_segments(ebcdic_bytes)
        
        assert "2バイト文字セグメントのバイト数が奇数です" in str(exc_info.value)


class TestInsertShiftCodes:
    """insert_shift_codes()メソッドのテスト"""
    
    def test_single_byte_only(self):
        """1バイト文字のみのセグメント"""
        segments = [(False, b'\x40\x41\x42')]
        result = ShiftCodeHandler.insert_shift_codes(segments)
        
        assert result == b'\x40\x41\x42'
    
    def test_double_byte_only(self):
        """2バイト文字のみのセグメント"""
        segments = [(True, b'\x64\x40\x65\x41')]
        result = ShiftCodeHandler.insert_shift_codes(segments)
        
        assert result == b'\x0e\x64\x40\x65\x41\x0f'
    
    def test_mixed_segments(self):
        """1バイト文字と2バイト文字の混在"""
        segments = [
            (False, b'\x40\x41'),
            (True, b'\x64\x40'),
            (False, b'\x42\x43')
        ]
        result = ShiftCodeHandler.insert_shift_codes(segments)
        
        assert result == b'\x40\x41\x0e\x64\x40\x0f\x42\x43'
    
    def test_consecutive_double_byte_segments(self):
        """連続する2バイト文字セグメント"""
        segments = [
            (True, b'\x64\x40'),
            (True, b'\x65\x41')
        ]
        result = ShiftCodeHandler.insert_shift_codes(segments)
        
        # 連続する2バイト文字は1組のシフトコードで囲まれる
        assert result == b'\x0e\x64\x40\x65\x41\x0f'
    
    def test_empty_segments(self):
        """空のセグメントリスト"""
        segments = []
        result = ShiftCodeHandler.insert_shift_codes(segments)
        
        assert result == b''
    
    def test_alternating_segments(self):
        """交互に切り替わるセグメント"""
        segments = [
            (False, b'\x40'),
            (True, b'\x64\x40'),
            (False, b'\x41'),
            (True, b'\x65\x41'),
            (False, b'\x42')
        ]
        result = ShiftCodeHandler.insert_shift_codes(segments)
        
        assert result == b'\x40\x0e\x64\x40\x0f\x41\x0e\x65\x41\x0f\x42'


class TestRoundTrip:
    """ラウンドトリップテスト"""
    
    def test_detect_and_insert_round_trip(self):
        """検出と挿入のラウンドトリップ"""
        original = b'\x40\x41\x0e\x64\x40\x65\x41\x0f\x42\x43'
        
        # 検出
        segments = ShiftCodeHandler.detect_shift_segments(original)
        
        # 挿入
        result = ShiftCodeHandler.insert_shift_codes(segments)
        
        # 元のバイト列と一致するはず
        assert result == original
