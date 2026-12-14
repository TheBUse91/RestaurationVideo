from vrestore.formats import FORMATS, ExportFormat, format_default


def test_format_par_defaut_est_mp4_h264():
    assert format_default() == "mp4_h264"
    assert format_default() in FORMATS


def test_mp4_h264_encode_en_libx264():
    assert FORMATS["mp4_h264"].encode_args[:2] == ["-c:v", "libx264"]
    assert FORMATS["mp4_h264"].extension == "mp4"


def test_audio_mp3_sans_video():
    fmt = FORMATS["audio_mp3"]
    assert fmt.extension == "mp3"
    assert "-vn" in fmt.encode_args


def test_qualite_max_quasi_sans_perte():  # spec §7.3 « garder la qualité d'origine »
    fmt = FORMATS["qualite_max"]
    assert "libx264" in fmt.encode_args
    crf = fmt.encode_args[fmt.encode_args.index("-crf") + 1]
    assert int(crf) <= 16
    assert "qualité maximale" in fmt.explication_fr.lower()


def test_tous_les_formats_sont_expliques():
    assert set(FORMATS) >= {
        "mp4_h264", "mp4_hevc", "webm_vp9", "mkv", "qualite_max", "audio_mp3"
    }
    for fmt in FORMATS.values():
        assert isinstance(fmt, ExportFormat)
        assert fmt.label_fr and fmt.explication_fr and fmt.extension
        assert fmt.encode_args
