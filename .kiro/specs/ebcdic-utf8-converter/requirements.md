# 要件ドキュメント

## はじめに

本ドキュメントは、IBMメインフレームとのデータ交換を目的としたEBCDIC(CCSID 930)とUTF-8の相互変換ライブラリの要件を定義します。本ライブラリはPython 3.10で実装され、他のプロジェクトからimport可能な独立したモジュールとして提供されます。

## 用語集

- **System**: EBCDIC-UTF8変換ライブラリ全体
- **Converter**: EbcdicUtf8Converterクラス(メイン変換器)
- **SingleByteConverter**: 1バイト文字(Cp290)変換コンポーネント
- **DoubleByteConverter**: 2バイト文字(Cp930)変換コンポーネント
- **ShiftCodeHandler**: シフトイン/シフトアウトコード管理コンポーネント
- **ConversionTable**: EBCDIC⇔UTF-8マッピングテーブル
- **ShiftIn**: 2バイト文字開始を示す制御コード(0x0e)
- **ShiftOut**: 2バイト文字終了を示す制御コード(0x0f)
- **Segment**: シフトコードで区切られたバイト列の単位
- **CCSID_930**: IBMメインフレームで使用される日本語文字セット
- **Cp290**: CCSID 930の1バイト文字部分
- **Cp930**: CCSID 930の2バイト文字部分

## 要件

### 要件1: EBCDIC→UTF-8変換

**ユーザーストーリー**: データ交換アプリケーション開発者として、メインフレームから受信したEBCDICデータをUTF-8文字列に変換したい。これにより、Pythonアプリケーションで日本語テキストを処理できるようにする。

#### 受け入れ基準

1. WHEN 有効なEBCDICバイト列が提供される THEN THE Converter SHALL それをUTF-8文字列に変換する
2. WHEN EBCDICバイト列にシフトイン(0x0e)が含まれる THEN THE Converter SHALL 次のシフトアウト(0x0f)までを2バイト文字セグメントとして処理する
3. WHEN EBCDICバイト列にシフトコードが含まれない THEN THE Converter SHALL 全体を1バイト文字セグメントとして処理する
4. WHEN 2バイト文字セグメントを処理する THEN THE DoubleByteConverter SHALL Cp930変換テーブルを使用して変換する
5. WHEN 1バイト文字セグメントを処理する THEN THE SingleByteConverter SHALL Cp290変換テーブルを使用して変換する
6. WHEN 変換不可能なEBCDICバイトが含まれる AND エラーハンドラーがstrictモードである THEN THE Converter SHALL UnmappableCharacterError例外を発生させる
7. WHEN 変換不可能なEBCDICバイトが含まれる AND エラーハンドラーがignoreモードである THEN THE Converter SHALL 該当バイトをスキップして変換を継続する
8. WHEN 変換不可能なEBCDICバイトが含まれる AND エラーハンドラーがreplaceモードである THEN THE Converter SHALL 該当バイトを置換文字に置き換えて変換を継続する

### 要件2: UTF-8→EBCDIC変換

**ユーザーストーリー**: データ交換アプリケーション開発者として、UTF-8文字列をEBCDICバイト列に変換したい。これにより、メインフレームへ日本語データを送信できるようにする。

#### 受け入れ基準

1. WHEN 有効なUTF-8文字列が提供される THEN THE Converter SHALL それをEBCDICバイト列に変換する
2. WHEN UTF-8文字列に2バイト文字が含まれる THEN THE Converter SHALL 該当文字の前にシフトイン(0x0e)を挿入する
3. WHEN 2バイト文字セグメントが終了する THEN THE Converter SHALL シフトアウト(0x0f)を挿入する
4. WHEN 連続する2バイト文字が存在する THEN THE Converter SHALL それらを1組のシフトコードで囲む
5. WHEN UTF-8文字が1バイト文字として変換可能である THEN THE SingleByteConverter SHALL Cp290変換テーブルを使用して変換する
6. WHEN UTF-8文字が2バイト文字として変換可能である THEN THE DoubleByteConverter SHALL Cp930変換テーブルを使用して変換する
7. WHEN 変換不可能なUTF-8文字が含まれる AND エラーハンドラーがstrictモードである THEN THE Converter SHALL UnmappableCharacterError例外を発生させる
8. WHEN 変換不可能なUTF-8文字が含まれる AND エラーハンドラーがignoreモードである THEN THE Converter SHALL 該当文字をスキップして変換を継続する
9. WHEN 変換不可能なUTF-8文字が含まれる AND エラーハンドラーがreplaceモードである THEN THE Converter SHALL 該当文字を置換文字に置き換えて変換を継続する

### 要件3: 変換テーブル管理

**ユーザーストーリー**: システム管理者として、変換テーブルファイルを指定してライブラリを初期化したい。これにより、異なる文字セットや更新されたテーブルを使用できるようにする。

#### 受け入れ基準

1. WHEN Converterが初期化される THEN THE System SHALL 指定された1バイト文字変換テーブルファイルを読み込む
2. WHEN Converterが初期化される THEN THE System SHALL 指定された2バイト文字変換テーブルファイルを読み込む
3. WHEN 変換テーブルファイルが存在しない THEN THE System SHALL TableLoadError例外を発生させる
4. WHEN 変換テーブルファイルの形式が不正である THEN THE System SHALL TableLoadError例外を発生させる
5. WHEN 変換テーブルが読み込まれる THEN THE System SHALL EBCDIC→UTF-8マッピングを構築する
6. WHEN 変換テーブルが読み込まれる THEN THE System SHALL UTF-8→EBCDICマッピングを構築する
7. WHEN 変換テーブルが読み込まれる THEN THE System SHALL マッピングの一意性を検証する
8. WHEN 変換テーブルが読み込まれる THEN THE System SHALL 双方向マッピングの整合性を検証する

### 要件4: シフトコード処理

**ユーザーストーリー**: データ交換アプリケーション開発者として、シフトコードが正しく処理されることを保証したい。これにより、1バイト文字と2バイト文字の混在データを正確に変換できるようにする。

#### 受け入れ基準

1. WHEN EBCDICバイト列にシフトイン(0x0e)が含まれる THEN THE ShiftCodeHandler SHALL 2バイト文字セグメントの開始を検出する
2. WHEN EBCDICバイト列にシフトアウト(0x0f)が含まれる THEN THE ShiftCodeHandler SHALL 2バイト文字セグメントの終了を検出する
3. WHEN シフトコードでセグメント分割する THEN THE ShiftCodeHandler SHALL シフトコード自体をセグメントに含めない
4. WHEN シフトインとシフトアウトが対応していない THEN THE System SHALL InvalidShiftCodeError例外を発生させる
5. WHEN 2バイト文字セグメントのバイト数が奇数である THEN THE System SHALL InvalidSegmentError例外を発生させる
6. WHEN UTF-8からEBCDICに変換する THEN THE ShiftCodeHandler SHALL 2バイト文字セグメントの前後にシフトコードを挿入する
7. WHEN 連続する2バイト文字が存在する THEN THE ShiftCodeHandler SHALL 冗長なシフトコードペア(0x0f 0x0e)を挿入しない

### 要件5: エラーハンドリング

**ユーザーストーリー**: データ交換アプリケーション開発者として、変換エラーの処理方法を選択したい。これにより、アプリケーションの要件に応じた適切なエラー処理を実現する。

#### 受け入れ基準

1. WHEN Converterが初期化される THEN THE System SHALL エラーハンドラーモード(strict/ignore/replace)を受け入れる
2. WHERE エラーハンドラーがstrictモードである WHEN 変換不可能な文字が検出される THEN THE Converter SHALL 例外を発生させる
3. WHERE エラーハンドラーがignoreモードである WHEN 変換不可能な文字が検出される THEN THE Converter SHALL 該当文字をスキップする
4. WHERE エラーハンドラーがreplaceモードである WHEN 変換不可能な文字が検出される THEN THE Converter SHALL 該当文字を置換文字に置き換える
5. WHEN エラーが発生する THEN THE System SHALL エラーメッセージに機密情報を含めない
6. WHEN 例外が発生する THEN THE System SHALL 適切な例外型(UnmappableCharacterError/InvalidShiftCodeError/InvalidSegmentError/TableLoadError)を使用する

### 要件6: パフォーマンス最適化

**ユーザーストーリー**: データ交換アプリケーション開発者として、大量データを効率的に変換したい。これにより、高スループットのデータ交換を実現する。

#### 受け入れ基準

1. WHEN Converterが初期化される THEN THE System SHALL 変換テーブルをメモリ上にキャッシュする
2. WHEN 変換処理が実行される THEN THE System SHALL キャッシュされたテーブルを使用する
3. WHEN 文字を検索する THEN THE System SHALL O(1)の辞書検索を使用する
4. WHEN バイト列を結合する THEN THE System SHALL 効率的なバイト列操作(bytes/bytearray)を使用する
5. WHEN 小規模データ(1KB未満)を変換する THEN THE System SHALL 1ミリ秒未満で処理を完了する
6. WHEN 中規模データ(1MB未満)を変換する THEN THE System SHALL 100ミリ秒未満で処理を完了する

### 要件7: モジュール性と再利用性

**ユーザーストーリー**: データ交換アプリケーション開発者として、本ライブラリを独立したモジュールとして使用したい。これにより、様々なプロジェクトで文字コード変換機能を再利用できるようにする。

#### 受け入れ基準

1. THE System SHALL Python 3.10で実装される
2. THE System SHALL 標準ライブラリのみを使用する(外部依存なし)
3. THE System SHALL 他のプロジェクトからimport可能なモジュールとして提供される
4. THE System SHALL データ交換アプリケーションから独立して動作する
5. THE System SHALL 明確なパブリックAPIを提供する
6. THE System SHALL 型ヒント(typing)を使用する
7. THE System SHALL 適切なドキュメント文字列(docstring)を含む

### 要件8: テスト可能性

**ユーザーストーリー**: ライブラリ開発者として、変換の正確性を検証したい。これにより、高品質で信頼性の高いライブラリを提供する。

#### 受け入れ基準

1. THE System SHALL ユニットテストをサポートする設計である
2. THE System SHALL プロパティベーステストをサポートする設計である
3. THE System SHALL 各コンポーネントを独立してテスト可能である
4. THE System SHALL テスト用のモックやスタブを容易に作成できる設計である
5. THE System SHALL 変換の可逆性を検証可能である
6. THE System SHALL シフトコードの正当性を検証可能である
7. THE System SHALL エラーハンドリングの一貫性を検証可能である
