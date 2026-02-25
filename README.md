バイブコーディングのお試しとして作成したページです。
動作保証などはありません。

# EBCDIC-UTF8変換ライブラリ

IBMメインフレームとのデータ交換を目的とした、EBCDIC(CCSID 930)とUTF-8の相互変換を行うPythonライブラリです。

## 特徴

- **CCSID 930サポート**: 日本語環境で使用される1バイト文字(Cp290)と2バイト文字(Cp930)の混在データに対応
- **シフトコード処理**: シフトイン(0x0e)とシフトアウト(0x0f)を自動的に処理
- **柔軟なエラーハンドリング**: strict、ignore、replaceの3つのモードから選択可能
- **高パフォーマンス**: 変換テーブルのメモリキャッシュとO(1)辞書検索
- **型安全**: 完全な型ヒント対応
- **依存関係なし**: Python標準ライブラリのみで動作

## インストール

```bash
# プロジェクトディレクトリに配置
# 必要な変換テーブルファイルも同じディレクトリに配置してください:
# - Cp290-utf8.txt (1バイト文字変換テーブル)
# - Cp930-UTF8.csv (2バイト文字変換テーブル)
```

## 必要要件

- Python 3.10以上

## 使用例

### 基本的な使用方法

```python
from ebcdic_utf8_converter import EbcdicUtf8Converter

# 変換器の初期化
converter = EbcdicUtf8Converter()

# EBCDIC → UTF-8変換
ebcdic_data = b'\xc8\xc5\xd3\xd3\xd6'  # "HELLO"のEBCDIC表現
utf8_text = converter.ebcdic_to_utf8(ebcdic_data)
print(utf8_text)  # "HELLO"

# UTF-8 → EBCDIC変換
utf8_text = "HELLO"
ebcdic_data = converter.utf8_to_ebcdic(utf8_text)
print(ebcdic_data.hex())
```

### 日本語文字の変換

```python
from ebcdic_utf8_converter import EbcdicUtf8Converter

converter = EbcdicUtf8Converter()

# 日本語テキストの変換
utf8_text = "こんにちは"
ebcdic_data = converter.utf8_to_ebcdic(utf8_text)

# 逆変換
result = converter.ebcdic_to_utf8(ebcdic_data)
print(result)  # "こんにちは"
```

### 1バイト文字と2バイト文字の混在

```python
from ebcdic_utf8_converter import EbcdicUtf8Converter

converter = EbcdicUtf8Converter()

# 英数字と日本語の混在テキスト
utf8_text = "Hello世界123"
ebcdic_data = converter.utf8_to_ebcdic(utf8_text)

# シフトコードが自動的に挿入されます
# 1バイト文字 → シフトイン(0x0e) → 2バイト文字 → シフトアウト(0x0f) → 1バイト文字
```

### エラーハンドリング

#### strictモード（デフォルト）

変換不可能な文字が含まれる場合、例外を発生させます。

```python
from ebcdic_utf8_converter import EbcdicUtf8Converter, UnmappableCharacterError

converter = EbcdicUtf8Converter(error_handler="strict")

try:
    # 絵文字は変換テーブルに存在しないため例外が発生
    result = converter.utf8_to_ebcdic("Hello😀World")
except UnmappableCharacterError as e:
    print(f"変換エラー: {e}")
    print(f"変換不可能な文字: {e.char}")
    print(f"位置: {e.position}")
```

#### ignoreモード

変換不可能な文字をスキップします。

```python
from ebcdic_utf8_converter import EbcdicUtf8Converter

converter = EbcdicUtf8Converter(error_handler="ignore")

# 絵文字はスキップされ、"HelloWorld"に変換される
result = converter.utf8_to_ebcdic("Hello😀World")
utf8_result = converter.ebcdic_to_utf8(result)
print(utf8_result)  # "HelloWorld"
```

#### replaceモード

変換不可能な文字を置換文字（'?'）に置き換えます。

```python
from ebcdic_utf8_converter import EbcdicUtf8Converter

converter = EbcdicUtf8Converter(error_handler="replace")

# 絵文字は'?'に置き換えられる
result = converter.utf8_to_ebcdic("Hello😀World")
utf8_result = converter.ebcdic_to_utf8(result)
print(utf8_result)  # "Hello?World"
```

### カスタム変換テーブルの使用

```python
from ebcdic_utf8_converter import EbcdicUtf8Converter

# カスタムテーブルファイルを指定
converter = EbcdicUtf8Converter(
    single_byte_table_path="custom_cp290.txt",
    double_byte_table_path="custom_cp930.csv",
    error_handler="strict"
)

utf8_text = "カスタムテーブル"
ebcdic_data = converter.utf8_to_ebcdic(utf8_text)
```

## APIリファレンス

### EbcdicUtf8Converter

メイン変換クラス。EBCDIC(CCSID 930)とUTF-8の相互変換を提供します。

#### `__init__(single_byte_table_path, double_byte_table_path, error_handler)`

変換器を初期化します。

**パラメータ:**
- `single_byte_table_path` (str, optional): 1バイト文字変換テーブルのパス。デフォルト: `"Cp290-utf8.txt"`
- `double_byte_table_path` (str, optional): 2バイト文字変換テーブルのパス。デフォルト: `"Cp930-UTF8.csv"`
- `error_handler` (str, optional): エラーハンドリング方式。`"strict"`, `"ignore"`, `"replace"`のいずれか。デフォルト: `"strict"`

**例外:**
- `TableLoadError`: 変換テーブルの読み込みに失敗した場合
- `ValueError`: error_handlerが不正な値の場合

**例:**
```python
converter = EbcdicUtf8Converter(
    single_byte_table_path="Cp290-utf8.txt",
    double_byte_table_path="Cp930-UTF8.csv",
    error_handler="strict"
)
```

#### `ebcdic_to_utf8(ebcdic_bytes)`

EBCDICバイト列をUTF-8文字列に変換します。

**パラメータ:**
- `ebcdic_bytes` (bytes): EBCDIC形式のバイト列

**戻り値:**
- `str`: UTF-8文字列

**例外:**
- `UnmappableCharacterError`: 変換不可能な文字が含まれる場合（strictモード時）
- `InvalidShiftCodeError`: シフトコードが不正な場合
- `InvalidSegmentError`: セグメントが不正な場合

**例:**
```python
ebcdic_data = b'\x0e\x42\x41\x0f'
utf8_text = converter.ebcdic_to_utf8(ebcdic_data)
```

#### `utf8_to_ebcdic(utf8_string)`

UTF-8文字列をEBCDICバイト列に変換します。

**パラメータ:**
- `utf8_string` (str): UTF-8文字列

**戻り値:**
- `bytes`: EBCDIC形式のバイト列

**例外:**
- `UnmappableCharacterError`: 変換不可能な文字が含まれる場合（strictモード時）

**例:**
```python
utf8_text = "こんにちは"
ebcdic_data = converter.utf8_to_ebcdic(utf8_text)
```

### SingleByteConverter

1バイト文字(Cp290)の変換を行うクラス。

#### `__init__(table_path)`

1バイト文字変換器を初期化します。

**パラメータ:**
- `table_path` (str): Cp290変換テーブルのパス

**例外:**
- `TableLoadError`: テーブルファイルの読み込みに失敗した場合

#### `ebcdic_to_utf8(ebcdic_byte)`

EBCDIC 1バイトをUTF-8文字に変換します。

**パラメータ:**
- `ebcdic_byte` (int): EBCDICバイト値(0x00-0xFF)

**戻り値:**
- `str`: 対応するUTF-8文字

**例外:**
- `UnmappableCharacterError`: マッピングが存在しない場合

#### `utf8_to_ebcdic(utf8_char)`

UTF-8文字をEBCDIC 1バイトに変換します。

**パラメータ:**
- `utf8_char` (str): UTF-8文字(1文字)

**戻り値:**
- `int`: 対応するEBCDICバイト値

**例外:**
- `UnmappableCharacterError`: マッピングが存在しない場合

### DoubleByteConverter

2バイト文字(Cp930)の変換を行うクラス。

#### `__init__(table_path)`

2バイト文字変換器を初期化します。

**パラメータ:**
- `table_path` (str): Cp930変換テーブルのパス

**例外:**
- `TableLoadError`: テーブルファイルの読み込みに失敗した場合

#### `ebcdic_to_utf8(ebcdic_bytes)`

EBCDIC 2バイト列をUTF-8文字に変換します。

**パラメータ:**
- `ebcdic_bytes` (bytes): EBCDICバイト列(2バイト単位)

**戻り値:**
- `str`: 対応するUTF-8文字

**例外:**
- `UnmappableCharacterError`: マッピングが存在しない場合

#### `utf8_to_ebcdic(utf8_char)`

UTF-8文字をEBCDIC 2バイト列に変換します。

**パラメータ:**
- `utf8_char` (str): UTF-8文字(1文字)

**戻り値:**
- `bytes`: 対応するEBCDICバイト列(2バイト)

**例外:**
- `UnmappableCharacterError`: マッピングが存在しない場合

### ShiftCodeHandler

シフトイン/シフトアウトコードの管理を行うクラス。

#### 定数

- `SHIFT_IN` (int): シフトインコード (0x0e) - 2バイト文字開始
- `SHIFT_OUT` (int): シフトアウトコード (0x0f) - 2バイト文字終了

#### `detect_shift_segments(ebcdic_bytes)` (静的メソッド)

EBCDICバイト列をシフトコードで分割します。

**パラメータ:**
- `ebcdic_bytes` (bytes): EBCDICバイト列

**戻り値:**
- `list[tuple[bool, bytes]]`: (is_double_byte, segment)のリスト

**例外:**
- `InvalidShiftCodeError`: シフトコードが不正な場合
- `InvalidSegmentError`: セグメントが不正な場合

#### `insert_shift_codes(segments)` (静的メソッド)

セグメントリストにシフトコードを挿入します。

**パラメータ:**
- `segments` (list[tuple[bool, bytes]]): (is_double_byte, segment)のリスト

**戻り値:**
- `bytes`: シフトコード付きEBCDICバイト列

### CharacterDetector

UTF-8文字の種別判定を行うクラス。

#### `is_single_byte_char(utf8_char, single_byte_table)` (静的メソッド)

UTF-8文字が1バイト文字として変換可能か判定します。

**パラメータ:**
- `utf8_char` (str): UTF-8文字
- `single_byte_table` (dict): 1バイト文字変換テーブル

**戻り値:**
- `bool`: 1バイト文字として変換可能な場合True

#### `is_double_byte_char(utf8_char, double_byte_table)` (静的メソッド)

UTF-8文字が2バイト文字として変換可能か判定します。

**パラメータ:**
- `utf8_char` (str): UTF-8文字
- `double_byte_table` (dict): 2バイト文字変換テーブル

**戻り値:**
- `bool`: 2バイト文字として変換可能な場合True

### 例外クラス

#### ConversionError

すべての変換エラーの基底クラス。

#### UnmappableCharacterError

変換不可能な文字が検出された場合に発生します。

**属性:**
- `char`: 変換不可能な文字
- `position`: 文字の位置
- `direction`: 変換方向（"ebcdic_to_utf8"または"utf8_to_ebcdic"）

#### InvalidShiftCodeError

シフトコードが不正な場合に発生します。

**属性:**
- `message`: エラーメッセージ
- `position`: エラーが発生した位置

#### InvalidSegmentError

セグメントが不正な場合に発生します。

**属性:**
- `message`: エラーメッセージ
- `segment_data`: 不正なセグメントデータ

#### TableLoadError

変換テーブルの読み込みに失敗した場合に発生します。

**属性:**
- `message`: エラーメッセージ
- `file_path`: テーブルファイルのパス

## アーキテクチャ

本ライブラリは以下のコンポーネントで構成されています：

```
EbcdicUtf8Converter (メイン変換器)
├── SingleByteConverter (1バイト文字変換)
│   └── Cp290変換テーブル
├── DoubleByteConverter (2バイト文字変換)
│   └── Cp930変換テーブル
├── ShiftCodeHandler (シフトコード処理)
└── CharacterDetector (文字種別判定)
```

### 変換フロー

#### EBCDIC → UTF-8

1. シフトコードでセグメント分割
2. 各セグメントを1バイト文字または2バイト文字として変換
3. 結果を結合

#### UTF-8 → EBCDIC

1. 各文字の種別を判定（1バイト/2バイト）
2. セグメント化
3. シフトコードを挿入
4. 結果を結合

## パフォーマンス

- **小規模データ** (1KB未満): < 1ms
- **中規模データ** (1MB未満): < 100ms
- **変換テーブル**: 初期化時にメモリキャッシュ
- **文字検索**: O(1)の辞書検索

## テスト

```bash
# すべてのテストを実行
pytest

# 特定のテストファイルを実行
pytest tests/test_converter.py

# カバレッジレポート付きで実行
pytest --cov=ebcdic_utf8_converter
```

## ライセンス

このプロジェクトのライセンス情報については、プロジェクトのライセンスファイルを参照してください。

## 貢献

バグ報告や機能リクエストは、プロジェクトのIssueトラッカーにお願いします。

## 謝辞

漢字コードについてはこちらを参考にさせていただきました。感謝いたします。
https://qiita.com/madilloar/items/12b9e270388c92d0482d
