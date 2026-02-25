# 設計ドキュメント: EBCDIC-UTF8変換ライブラリ

## 概要

本ライブラリは、IBMメインフレームとのデータ交換を目的とした、EBCDIC(CCSID 930)とUTF-8の相互変換機能を提供するPython 3.10モジュールです。CCSID 930は日本語環境で使用される文字セットで、1バイト文字(Cp290)と2バイト文字(Cp930)の混在をサポートします。2バイト文字の境界はシフトイン(0x0e)とシフトアウト(0x0f)の制御コードで管理されます。

本ライブラリは文字コード変換のみに特化しており、データ交換アプリケーションから独立したモジュールとして設計されています。変換不可能な文字に対する適切なエラーハンドリングを提供し、堅牢な文字コード変換を実現します。

## アーキテクチャ

```mermaid
graph TD
    A[データ交換アプリ] --> B[EbcdicUtf8Converter]
    B --> C[SingleByteConverter]
    B --> D[DoubleByteConverter]
    C --> E[Cp290変換テーブル]
    D --> F[Cp930変換テーブル]
    B --> G[ShiftCodeHandler]
```

## シーケンス図

### EBCDIC→UTF-8変換フロー

```mermaid
sequenceDiagram
    participant App as データ交換アプリ
    participant Conv as EbcdicUtf8Converter
    participant Shift as ShiftCodeHandler
    participant SB as SingleByteConverter
    participant DB as DoubleByteConverter
    
    App->>Conv: ebcdic_to_utf8(ebcdic_bytes)
    Conv->>Shift: detect_shift_codes(ebcdic_bytes)
    Shift-->>Conv: shift_segments
    loop 各セグメント
        alt 1バイト文字セグメント
            Conv->>SB: convert_single_byte(segment)
            SB-->>Conv: utf8_string
        else 2バイト文字セグメント
            Conv->>DB: convert_double_byte(segment)
            DB-->>Conv: utf8_string
        end
    end
    Conv-->>App: utf8_result
```

### UTF-8→EBCDIC変換フロー

```mermaid
sequenceDiagram
    participant App as データ交換アプリ
    participant Conv as EbcdicUtf8Converter
    participant Detect as CharacterDetector
    participant SB as SingleByteConverter
    participant DB as DoubleByteConverter
    participant Shift as ShiftCodeHandler
    
    App->>Conv: utf8_to_ebcdic(utf8_string)
    loop 各文字
        Conv->>Detect: detect_character_type(char)
        Detect-->>Conv: char_type
        alt 1バイト文字
            Conv->>SB: convert_to_single_byte(char)
            SB-->>Conv: ebcdic_byte
        else 2バイト文字
            Conv->>DB: convert_to_double_byte(char)
            DB-->>Conv: ebcdic_bytes
        end
    end
    Conv->>Shift: insert_shift_codes(ebcdic_bytes)
    Shift-->>Conv: ebcdic_with_shifts
    Conv-->>App: ebcdic_result
```

## コンポーネントとインターフェース

### コンポーネント1: EbcdicUtf8Converter

**目的**: EBCDIC(CCSID 930)とUTF-8の相互変換を統括するメインクラス

**インターフェース**:
```python
class EbcdicUtf8Converter:
    def __init__(self, 
                 single_byte_table_path: str = "Cp290-utf8.txt",
                 double_byte_table_path: str = "Cp930-UTF8.csv",
                 error_handler: str = "strict"):
        """
        変換器の初期化
        
        Args:
            single_byte_table_path: 1バイト文字変換テーブルのパス
            double_byte_table_path: 2バイト文字変換テーブルのパス
            error_handler: エラーハンドリング方式 ("strict", "ignore", "replace")
        """
        pass
    
    def ebcdic_to_utf8(self, ebcdic_bytes: bytes) -> str:
        """
        EBCDICバイト列をUTF-8文字列に変換
        
        Args:
            ebcdic_bytes: EBCDIC形式のバイト列
            
        Returns:
            UTF-8文字列
            
        Raises:
            ConversionError: 変換不可能な文字が含まれる場合(strictモード時)
        """
        pass
    
    def utf8_to_ebcdic(self, utf8_string: str) -> bytes:
        """
        UTF-8文字列をEBCDICバイト列に変換
        
        Args:
            utf8_string: UTF-8文字列
            
        Returns:
            EBCDIC形式のバイト列
            
        Raises:
            ConversionError: 変換不可能な文字が含まれる場合(strictモード時)
        """
        pass
```

**責務**:
- 変換テーブルの読み込みと管理
- 変換処理全体の制御
- エラーハンドリング戦略の適用
- 各サブコンポーネントの調整

### コンポーネント2: SingleByteConverter

**目的**: 1バイト文字(Cp290)の変換処理

**インターフェース**:
```python
class SingleByteConverter:
    def __init__(self, table_path: str):
        """
        1バイト文字変換器の初期化
        
        Args:
            table_path: Cp290変換テーブルのパス
        """
        pass
    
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
        pass
    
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
        pass
```

**責務**:
- Cp290変換テーブルの読み込みと解析
- 1バイト文字の双方向マッピング管理
- 変換不可能文字の検出

### コンポーネント3: DoubleByteConverter

**目的**: 2バイト文字(Cp930)の変換処理

**インターフェース**:
```python
class DoubleByteConverter:
    def __init__(self, table_path: str):
        """
        2バイト文字変換器の初期化
        
        Args:
            table_path: Cp930変換テーブルのパス
        """
        pass
    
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
        pass
    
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
        pass
```

**責務**:
- Cp930変換テーブルの読み込みと解析
- 2バイト文字の双方向マッピング管理
- 変換不可能文字の検出

### コンポーネント4: ShiftCodeHandler

**目的**: シフトイン/シフトアウトコードの管理

**インターフェース**:
```python
class ShiftCodeHandler:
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
        """
        pass
    
    @staticmethod
    def insert_shift_codes(segments: list[tuple[bool, bytes]]) -> bytes:
        """
        セグメントリストにシフトコードを挿入
        
        Args:
            segments: (is_double_byte, segment)のリスト
            
        Returns:
            シフトコード付きEBCDICバイト列
        """
        pass
```

**責務**:
- シフトイン/シフトアウトコードの検出
- バイト列のセグメント分割
- シフトコードの挿入と最適化(連続する2バイト文字の処理)

### コンポーネント5: CharacterDetector

**目的**: UTF-8文字の種別判定

**インターフェース**:
```python
class CharacterDetector:
    @staticmethod
    def is_single_byte_char(utf8_char: str, 
                           single_byte_table: dict) -> bool:
        """
        UTF-8文字が1バイト文字として変換可能か判定
        
        Args:
            utf8_char: UTF-8文字
            single_byte_table: 1バイト文字変換テーブル
            
        Returns:
            1バイト文字として変換可能な場合True
        """
        pass
    
    @staticmethod
    def is_double_byte_char(utf8_char: str, 
                           double_byte_table: dict) -> bool:
        """
        UTF-8文字が2バイト文字として変換可能か判定
        
        Args:
            utf8_char: UTF-8文字
            double_byte_table: 2バイト文字変換テーブル
            
        Returns:
            2バイト文字として変換可能な場合True
        """
        pass
```

**責務**:
- UTF-8文字の変換可能性判定
- 1バイト/2バイト文字の判別

## データモデル

### モデル1: ConversionTable

```python
class ConversionTable:
    ebcdic_to_utf8: dict[int, str]  # EBCDIC→UTF-8マッピング
    utf8_to_ebcdic: dict[str, int]  # UTF-8→EBCDICマッピング
```

**検証ルール**:
- ebcdic_to_utf8とutf8_to_ebcdicは相互に逆マッピングである
- すべてのキーは一意である
- 空のマッピングは許可されない

### モデル2: ConversionSegment

```python
class ConversionSegment:
    is_double_byte: bool  # 2バイト文字セグメントか
    data: bytes           # セグメントのバイトデータ
```

**検証ルール**:
- is_double_byteがTrueの場合、dataの長さは偶数である
- dataは空でない

### モデル3: ConversionResult

```python
class ConversionResult:
    success: bool                    # 変換成功フラグ
    result: str | bytes              # 変換結果
    errors: list[ConversionError]    # 発生したエラーのリスト
```

**検証ルール**:
- successがTrueの場合、errorsは空である
- successがFalseの場合、errorsは少なくとも1つのエラーを含む

## アルゴリズム擬似コード

### メインアルゴリズム: EBCDIC→UTF-8変換

```python
def ebcdic_to_utf8(ebcdic_bytes: bytes) -> str:
    """
    EBCDICバイト列をUTF-8文字列に変換
    
    事前条件:
    - ebcdic_bytesは有効なバイト列である
    - 変換テーブルが正しく初期化されている
    
    事後条件:
    - 戻り値は有効なUTF-8文字列である
    - 元のEBCDICバイト列の文字情報が保持されている
    - エラーハンドリング設定に従って処理されている
    
    ループ不変条件:
    - 処理済みセグメントは正しくUTF-8に変換されている
    - 未処理セグメントは元のEBCDIC形式を保持している
    """
    # ステップ1: シフトコードでセグメント分割
    segments = detect_shift_segments(ebcdic_bytes)
    
    # ステップ2: 各セグメントを変換
    result_parts = []
    for is_double_byte, segment_data in segments:
        # ループ不変条件: result_partsには正しく変換された文字列のみが含まれる
        if is_double_byte:
            # 2バイト文字として変換
            utf8_part = convert_double_byte_segment(segment_data)
        else:
            # 1バイト文字として変換
            utf8_part = convert_single_byte_segment(segment_data)
        
        result_parts.append(utf8_part)
    
    # ステップ3: 結果を結合
    result = "".join(result_parts)
    
    return result
```

**事前条件**:
- ebcdic_bytesは有効なバイト列である
- 変換テーブルが正しく初期化されている
- シフトコードが正しく配置されている(開始と終了が対応)

**事後条件**:
- 戻り値は有効なUTF-8文字列である
- 元のEBCDICバイト列の文字情報が保持されている
- エラーハンドリング設定に従って処理されている

**ループ不変条件**:
- 処理済みセグメントは正しくUTF-8に変換されている
- 未処理セグメントは元のEBCDIC形式を保持している
- result_partsの各要素は有効なUTF-8文字列である

### メインアルゴリズム: UTF-8→EBCDIC変換

```python
def utf8_to_ebcdic(utf8_string: str) -> bytes:
    """
    UTF-8文字列をEBCDICバイト列に変換
    
    事前条件:
    - utf8_stringは有効なUTF-8文字列である
    - 変換テーブルが正しく初期化されている
    
    事後条件:
    - 戻り値は有効なEBCDICバイト列である
    - 適切な位置にシフトコードが挿入されている
    - 元のUTF-8文字列の文字情報が保持されている
    
    ループ不変条件:
    - 処理済み文字は正しくEBCDICに変換されている
    - セグメント境界が正しく管理されている
    """
    # ステップ1: 文字ごとに変換とセグメント化
    segments = []
    current_segment = []
    current_is_double_byte = None
    
    for char in utf8_string:
        # ループ不変条件: segmentsには完成したセグメントのみが含まれる
        
        # 文字種別を判定
        is_double = is_double_byte_char(char)
        
        # セグメント境界チェック
        if current_is_double_byte is not None and current_is_double_byte != is_double:
            # セグメント境界: 現在のセグメントを保存
            segments.append((current_is_double_byte, bytes(current_segment)))
            current_segment = []
        
        # 文字を変換
        if is_double:
            ebcdic_bytes = convert_to_double_byte(char)
            current_segment.extend(ebcdic_bytes)
        else:
            ebcdic_byte = convert_to_single_byte(char)
            current_segment.append(ebcdic_byte)
        
        current_is_double_byte = is_double
    
    # 最後のセグメントを追加
    if current_segment:
        segments.append((current_is_double_byte, bytes(current_segment)))
    
    # ステップ2: シフトコードを挿入
    result = insert_shift_codes(segments)
    
    return result
```

**事前条件**:
- utf8_stringは有効なUTF-8文字列である
- 変換テーブルが正しく初期化されている
- すべての文字が変換可能である(またはエラーハンドリング設定に従う)

**事後条件**:
- 戻り値は有効なEBCDICバイト列である
- 適切な位置にシフトコード(0x0e, 0x0f)が挿入されている
- 元のUTF-8文字列の文字情報が保持されている
- 連続する2バイト文字は1組のシフトコードで囲まれている

**ループ不変条件**:
- 処理済み文字は正しくEBCDICに変換されている
- segmentsには完成したセグメントのみが含まれる
- current_segmentは現在処理中のセグメントのバイトを保持している
- セグメント境界が正しく管理されている

### サブアルゴリズム: シフトコード検出

```python
def detect_shift_segments(ebcdic_bytes: bytes) -> list[tuple[bool, bytes]]:
    """
    EBCDICバイト列をシフトコードで分割
    
    事前条件:
    - ebcdic_bytesは有効なバイト列である
    - シフトコードが正しく対応している
    
    事後条件:
    - すべてのバイトがいずれかのセグメントに含まれる
    - シフトコード自体はセグメントに含まれない
    - 各セグメントは正しい種別フラグを持つ
    
    ループ不変条件:
    - 処理済みバイトは正しくセグメント化されている
    - in_double_byteフラグは現在の状態を正しく反映している
    """
    segments = []
    current_segment = []
    in_double_byte = False
    
    i = 0
    while i < len(ebcdic_bytes):
        # ループ不変条件: segmentsには完成したセグメントのみが含まれる
        
        byte = ebcdic_bytes[i]
        
        if byte == 0x0e:  # シフトイン: 2バイト文字開始
            # 現在のセグメントを保存
            if current_segment:
                segments.append((in_double_byte, bytes(current_segment)))
                current_segment = []
            in_double_byte = True
        
        elif byte == 0x0f:  # シフトアウト: 2バイト文字終了
            # 現在のセグメントを保存
            if current_segment:
                segments.append((in_double_byte, bytes(current_segment)))
                current_segment = []
            in_double_byte = False
        
        else:
            # 通常のバイト
            current_segment.append(byte)
        
        i += 1
    
    # 最後のセグメントを追加
    if current_segment:
        segments.append((in_double_byte, bytes(current_segment)))
    
    return segments
```

**事前条件**:
- ebcdic_bytesは有効なバイト列である
- シフトイン(0x0e)とシフトアウト(0x0f)が正しく対応している
- 2バイト文字セグメントのバイト数は偶数である

**事後条件**:
- すべてのバイトがいずれかのセグメントに含まれる
- シフトコード(0x0e, 0x0f)自体はセグメントに含まれない
- 各セグメントは正しい種別フラグ(is_double_byte)を持つ
- セグメントの順序は元のバイト列の順序を保持している

**ループ不変条件**:
- 処理済みバイトは正しくセグメント化されている
- in_double_byteフラグは現在の状態を正しく反映している
- segmentsには完成したセグメントのみが含まれる
- current_segmentは現在処理中のセグメントのバイトを保持している

### サブアルゴリズム: シフトコード挿入

```python
def insert_shift_codes(segments: list[tuple[bool, bytes]]) -> bytes:
    """
    セグメントリストにシフトコードを挿入
    
    事前条件:
    - segmentsは有効なセグメントリストである
    - 各2バイト文字セグメントのバイト数は偶数である
    
    事後条件:
    - 2バイト文字セグメントの前後にシフトコードが挿入されている
    - 連続する2バイト文字セグメントは1組のシフトコードで囲まれている
    - 1バイト文字セグメントにはシフトコードが挿入されない
    
    ループ不変条件:
    - 処理済みセグメントは正しくシフトコード付きで結合されている
    """
    result = []
    prev_is_double_byte = False
    
    for is_double_byte, segment_data in segments:
        # ループ不変条件: resultには正しく処理されたバイト列が含まれる
        
        if is_double_byte and not prev_is_double_byte:
            # 2バイト文字セグメント開始: シフトインを挿入
            result.append(0x0e)
        
        elif not is_double_byte and prev_is_double_byte:
            # 1バイト文字セグメント開始: シフトアウトを挿入
            result.append(0x0f)
        
        # セグメントデータを追加
        result.extend(segment_data)
        
        prev_is_double_byte = is_double_byte
    
    # 最後が2バイト文字セグメントの場合、シフトアウトを追加
    if prev_is_double_byte:
        result.append(0x0f)
    
    return bytes(result)
```

**事前条件**:
- segmentsは有効なセグメントリストである
- 各セグメントのis_double_byteフラグは正しい
- 各2バイト文字セグメントのバイト数は偶数である

**事後条件**:
- 2バイト文字セグメントの前にシフトイン(0x0e)が挿入されている
- 2バイト文字セグメントの後にシフトアウト(0x0f)が挿入されている
- 連続する2バイト文字セグメントは1組のシフトコードで囲まれている
- 1バイト文字セグメントにはシフトコードが挿入されない
- すべてのセグメントデータが結果に含まれている

**ループ不変条件**:
- 処理済みセグメントは正しくシフトコード付きで結合されている
- resultには正しく処理されたバイト列が含まれる
- prev_is_double_byteは直前のセグメントの種別を正しく保持している

## 主要関数の形式仕様

### 関数1: ebcdic_to_utf8()

```python
def ebcdic_to_utf8(ebcdic_bytes: bytes) -> str:
    pass
```

**事前条件**:
- `ebcdic_bytes`は有効なバイト列である
- 変換テーブルが正しく初期化されている
- シフトコードが正しく配置されている

**事後条件**:
- 戻り値は有効なUTF-8文字列である
- `len(result) <= len(ebcdic_bytes)` (シフトコード分が削減される)
- 元のEBCDICバイト列の文字情報が保持されている
- エラーハンドリング設定に従って処理されている

**ループ不変条件**: N/A (内部でループを使用するが、この関数レベルでは該当なし)

### 関数2: utf8_to_ebcdic()

```python
def utf8_to_ebcdic(utf8_string: str) -> bytes:
    pass
```

**事前条件**:
- `utf8_string`は有効なUTF-8文字列である
- 変換テーブルが正しく初期化されている
- すべての文字が変換可能である(またはエラーハンドリング設定に従う)

**事後条件**:
- 戻り値は有効なEBCDICバイト列である
- 適切な位置にシフトコード(0x0e, 0x0f)が挿入されている
- 元のUTF-8文字列の文字情報が保持されている
- 連続する2バイト文字は1組のシフトコードで囲まれている

**ループ不変条件**: N/A (内部でループを使用するが、この関数レベルでは該当なし)

### 関数3: load_single_byte_table()

```python
def load_single_byte_table(table_path: str) -> ConversionTable:
    pass
```

**事前条件**:
- `table_path`は有効なファイルパスである
- ファイルはCp290形式である

**事後条件**:
- 戻り値は有効な変換テーブルである
- `ebcdic_to_utf8`と`utf8_to_ebcdic`は相互に逆マッピングである
- すべてのマッピングは一意である

**ループ不変条件**:
- 処理済み行は正しくテーブルに登録されている
- マッピングの一意性が保たれている

## 使用例

### 例1: 基本的な変換

```python
# 変換器の初期化
converter = EbcdicUtf8Converter(
    single_byte_table_path="Cp290-utf8.txt",
    double_byte_table_path="Cp930-UTF8.csv"
)

# EBCDIC→UTF-8変換
ebcdic_data = b'\x40\x0e\x64\x40\x0f\x40'  # 例: スペース + 2バイト文字 + スペース
utf8_result = converter.ebcdic_to_utf8(ebcdic_data)
print(utf8_result)

# UTF-8→EBCDIC変換
utf8_text = "こんにちは"
ebcdic_result = converter.utf8_to_ebcdic(utf8_text)
print(ebcdic_result.hex())
```

### 例2: エラーハンドリング

```python
# strictモード: 変換不可能文字でエラー
converter_strict = EbcdicUtf8Converter(error_handler="strict")
try:
    result = converter_strict.utf8_to_ebcdic("😀")  # 絵文字は変換不可
except ConversionError as e:
    print(f"変換エラー: {e}")

# ignoreモード: 変換不可能文字をスキップ
converter_ignore = EbcdicUtf8Converter(error_handler="ignore")
result = converter_ignore.utf8_to_ebcdic("Hello😀World")  # "HelloWorld"になる

# replaceモード: 変換不可能文字を置換
converter_replace = EbcdicUtf8Converter(error_handler="replace")
result = converter_replace.utf8_to_ebcdic("Hello😀World")  # "Hello?World"になる
```

### 例3: データ交換アプリケーションでの使用

```python
# データ交換アプリケーション側のコード
from ebcdic_utf8_converter import EbcdicUtf8Converter

# 変換器の初期化(アプリケーション起動時に1回)
converter = EbcdicUtf8Converter()

# メインフレームからデータ受信
def receive_from_mainframe(socket):
    ebcdic_data = socket.recv(1024)
    utf8_text = converter.ebcdic_to_utf8(ebcdic_data)
    return utf8_text

# メインフレームへデータ送信
def send_to_mainframe(socket, utf8_text):
    ebcdic_data = converter.utf8_to_ebcdic(utf8_text)
    socket.send(ebcdic_data)
```

## 正確性プロパティ

*プロパティとは、システムのすべての有効な実行において真であるべき特性や動作のことです。プロパティは、人間が読める仕様と機械で検証可能な正確性保証の橋渡しとなります。*

### プロパティ1: EBCDIC→UTF-8→EBCDICラウンドトリップ

*すべての*有効なEBCDICバイト列に対して、EBCDIC→UTF-8→EBCDICの変換を行うと、シフトコードの正規化を除いて元のバイト列と等価になる

**検証: 要件1.1, 1.2, 2.1**

### プロパティ2: UTF-8→EBCDIC→UTF-8ラウンドトリップ

*すべての*変換可能なUTF-8文字列に対して、UTF-8→EBCDIC→UTF-8の変換を行うと、元の文字列と完全に一致する

**検証: 要件2.1, 1.1**

### プロパティ3: シフトコードの対応性

*すべての*UTF-8文字列に対して、UTF-8→EBCDIC変換で生成されるEBCDICバイト列内のシフトイン(0x0e)とシフトアウト(0x0f)の数が等しく、正しく対応している

**検証: 要件2.2, 2.3, 4.1, 4.2**

### プロパティ4: シフトコードの最適化

*すべての*UTF-8文字列に対して、UTF-8→EBCDIC変換で生成されるEBCDICバイト列に冗長なシフトコードペア(0x0f 0x0e)が含まれない

**検証: 要件2.4, 4.7**

### プロパティ5: セグメント分割の正確性

*すべての*シフトコードを含むEBCDICバイト列に対して、セグメント分割後の各セグメントにシフトコード自体が含まれず、すべてのバイトがいずれかのセグメントに含まれる

**検証: 要件1.2, 4.3**

### プロパティ6: 2バイト文字セグメントの偶数性

*すべての*2バイト文字セグメントに対して、そのバイト数は偶数である

**検証: 要件4.5**

### プロパティ7: strictモードでの例外発生

*すべての*変換不可能な文字に対して、strictモードのConverterは必ずUnmappableCharacterError例外を発生させる

**検証: 要件1.6, 2.7, 5.2**

### プロパティ8: ignoreモードでのスキップ

*すべての*変換不可能な文字を含む入力に対して、ignoreモードのConverterは該当文字をスキップし、変換可能な文字のみを変換する

**検証: 要件1.7, 2.8, 5.3**

### プロパティ9: replaceモードでの置換

*すべての*変換不可能な文字を含む入力に対して、replaceモードのConverterは該当文字を置換文字に置き換えて変換を継続する

**検証: 要件1.8, 2.9, 5.4**

### プロパティ10: 例外型の正確性

*すべての*エラーケースに対して、適切な例外型(UnmappableCharacterError/InvalidShiftCodeError/InvalidSegmentError/TableLoadError)が発生する

**検証: 要件5.6**

## エラーハンドリング

### エラーシナリオ1: 変換不可能文字

**条件**: UTF-8文字列に変換テーブルに存在しない文字が含まれる

**応答**:
- `strict`モード: `UnmappableCharacterError`例外を発生
- `ignore`モード: 該当文字をスキップして変換を継続
- `replace`モード: 該当文字を置換文字(例: '?')に置き換えて変換を継続

**回復**: アプリケーション側でエラーハンドリング設定を選択し、適切に処理

### エラーシナリオ2: 不正なシフトコード

**条件**: EBCDICバイト列のシフトコードが対応していない(開始と終了が不一致)

**応答**: `InvalidShiftCodeError`例外を発生

**回復**: 入力データの検証とエラーログの記録

### エラーシナリオ3: 変換テーブル読み込みエラー

**条件**: 変換テーブルファイルが存在しない、または形式が不正

**応答**: `TableLoadError`例外を発生

**回復**: ファイルパスの確認とテーブルファイルの修復

### エラーシナリオ4: 2バイト文字セグメントの奇数バイト

**条件**: 2バイト文字セグメント内のバイト数が奇数

**応答**: `InvalidSegmentError`例外を発生

**回復**: 入力データの検証とエラーログの記録

## テスト戦略

### ユニットテスト方針

各コンポーネントを独立してテストし、以下をカバーする:

- `SingleByteConverter`: Cp290テーブルの全文字の双方向変換
- `DoubleByteConverter`: Cp930テーブルの代表的な文字の双方向変換
- `ShiftCodeHandler`: シフトコードの検出と挿入の正確性
- `CharacterDetector`: 文字種別判定の正確性
- `EbcdicUtf8Converter`: 統合変換処理の正確性

### プロパティベーステスト方針

**プロパティテストライブラリ**: Hypothesis

以下のプロパティをテストする:

1. **可逆性プロパティ**: 任意の有効なEBCDICバイト列に対して、EBCDIC→UTF-8→EBCDICの変換が元のデータを保持する
2. **文字保存性プロパティ**: 任意の変換可能なUTF-8文字列に対して、UTF-8→EBCDIC→UTF-8の変換が元の文字列を保持する
3. **シフトコード正当性プロパティ**: 任意のUTF-8文字列から生成されたEBCDICバイト列のシフトコードが正しく対応している
4. **セグメント最適化プロパティ**: 連続する2バイト文字が1組のシフトコードで囲まれている
5. **エラーハンドリング一貫性プロパティ**: エラーハンドリング設定に従って一貫した動作をする

**テストデータ生成戦略**:
- 1バイト文字のみの文字列
- 2バイト文字のみの文字列
- 1バイト文字と2バイト文字の混在文字列
- 変換不可能文字を含む文字列
- 空文字列とエッジケース

### 統合テスト方針

実際のデータ交換シナリオを模擬してテストする:

- メインフレームから受信したデータの変換
- メインフレームへ送信するデータの変換
- 大量データの変換パフォーマンス
- エラーケースの処理

## パフォーマンス考慮事項

### 変換テーブルのキャッシング

変換テーブルは初期化時に一度だけ読み込み、メモリ上にキャッシュする。これにより、変換処理のたびにファイルI/Oが発生することを防ぐ。

**期待される効果**:
- 初回変換: O(n) + テーブル読み込みコスト
- 2回目以降の変換: O(n)のみ

### 双方向マッピングの事前構築

EBCDIC→UTF-8とUTF-8→EBCDICの両方向のマッピングを初期化時に構築する。これにより、変換時の検索コストを削減する。

**期待される効果**:
- 変換時の文字検索: O(1) (辞書検索)

### バイト列の効率的な処理

バイト列の結合には`bytes()`や`bytearray()`を使用し、文字列連結の非効率性を回避する。

**期待される効果**:
- 大量データの変換でもメモリ効率が良い

### 想定される処理速度

- 小規模データ(1KB未満): < 1ms
- 中規模データ(1MB未満): < 100ms
- 大規模データ(10MB未満): < 1秒

## セキュリティ考慮事項

### 入力検証

すべての入力データに対して以下の検証を行う:

- バイト列の長さチェック(メモリ枯渇攻撃の防止)
- シフトコードの正当性チェック(不正データの検出)
- 文字列の有効性チェック(不正なUTF-8シーケンスの検出)

### エラー情報の制限

エラーメッセージには機密情報(ファイルパス、内部状態など)を含めない。

### 変換テーブルの整合性

変換テーブルファイルの改ざんを検出するため、初期化時にテーブルの整合性を検証する:

- マッピングの一意性チェック
- 双方向マッピングの整合性チェック
- 必須文字の存在チェック

## 依存関係

### 標準ライブラリ

- `typing`: 型ヒントのサポート
- `pathlib`: ファイルパス操作
- `csv`: CSV形式の変換テーブル読み込み

### 外部ライブラリ

なし(標準ライブラリのみで実装)

### 開発時の依存関係

- `pytest`: ユニットテストフレームワーク
- `hypothesis`: プロパティベーステストライブラリ
- `mypy`: 静的型チェック
- `black`: コードフォーマッター
- `flake8`: リンター
