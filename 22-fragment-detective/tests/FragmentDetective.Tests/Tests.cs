using System.Net.Http.Headers;
using System.Text.Json;
using FragmentDetective;
using Microsoft.AspNetCore.Mvc.Testing;

public class FeatureTests
{
    [Fact]
    public void Extra_feature_names_match_the_count()
        => Assert.Equal(Features.Count, Features.HistogramSize + Features.ExtraNames.Length);

    [Fact]
    public void Histogram_sums_to_one()
    {
        var b = new byte[512];
        new Random(1).NextBytes(b);
        var f = Features.Compute(b);
        Assert.Equal(1.0, f.Take(256).Sum(), 4);
    }

    [Fact]
    public void Entropy_is_zero_for_a_constant_block_and_eight_for_all_byte_values()
    {
        Assert.Equal(0, Features.Entropy(new byte[512]), 6);
        var all = Enumerable.Range(0, 512).Select(i => (byte)(i % 256)).ToArray();
        Assert.Equal(8, Features.Entropy(all), 6);
    }

    [Fact]
    public void Text_is_printable_and_jpeg_stuffing_is_counted()
    {
        var text = System.Text.Encoding.ASCII.GetBytes(string.Concat(Enumerable.Repeat("The quick brown fox. ", 25)))[..512];
        Assert.Equal(1.0, Features.Compute(text)[Features.HistogramSize + 3], 6);
        var jpeg = new byte[512];
        for (int i = 0; i < 512; i += 2) { jpeg[i] = 0xFF; jpeg[i + 1] = 0x00; }
        Assert.Equal(256 / 16f, Features.Compute(jpeg)[Features.HistogramSize + 9], 4);
    }
}

public class BaselineTests
{
    [Fact]
    public void Magic_numbers_are_recognised_only_at_the_start()
    {
        Assert.Equal("jpg", Baselines.MagicBytes(new byte[] { 0xFF, 0xD8, 0xFF, 0xE0, 1, 2 }));
        Assert.Equal("elf", Baselines.MagicBytes(new byte[] { 0x7F, (byte)'E', (byte)'L', (byte)'F', 2 }));
        Assert.Equal("pdf", Baselines.MagicBytes(System.Text.Encoding.ASCII.GetBytes("%PDF-1.7")));
        Assert.Equal("unknown", Baselines.MagicBytes(new byte[] { 1, 0xFF, 0xD8, 0xFF }));
    }
}

public class DataAndModelTests
{
    static readonly List<Fragment> All = FragmentData.Load(Path.Combine(FragmentData.FindRoot(AppContext.BaseDirectory), "data"));

    [Fact]
    public void Dataset_has_three_splits_with_no_file_in_two_of_them()
    {
        Assert.Equal(8820, All.Count);
        Assert.Equal(new[] { "test", "train", "val" }, All.Select(f => f.Split).Distinct().OrderBy(s => s).ToArray());
        var sources = All.GroupBy(f => f.Source).Where(g => g.Select(f => f.Split).Distinct().Count() > 1).ToList();
        Assert.Empty(sources);
        Assert.All(All, f => Assert.True(f.Offset >= 1024, "blocks never come from the first 1,024 bytes"));
        Assert.Equal(14, All.Select(f => f.Type).Distinct().Count());
    }

    [Fact]
    public void A_small_model_learns_far_better_than_chance_and_saves_and_loads()
    {
        var rng = new Random(3);
        var train = All.Where(f => f.Split == "train").OrderBy(_ => rng.Next()).Take(1400).Select(f => (f.Type, f.Bytes)).ToList();
        var val = All.Where(f => f.Split == "val").ToList();
        var d = Detector.Train(train, Detector.Candidates[0]);
        var guesses = d.PredictMany(val.Select(f => f.Bytes).ToList());
        double acc = val.Zip(guesses).Count(p => p.First.Type == p.Second.Type) / (double)val.Count;
        Assert.True(acc > 0.4, $"accuracy {acc:P1} should be far above chance (7.1%)");
        Assert.Equal(14, d.Classes.Length);
        var path = Path.Combine(Path.GetTempPath(), $"fd-{Guid.NewGuid():N}.zip");
        d.Save(path);
        var back = Detector.Load(path);
        var one = val[0].Bytes;
        Assert.Equal(d.Predict(one).Type, back.Predict(one).Type);
        Assert.All(back.Predict(one).Top, t => Assert.InRange(t.P, 0f, 1f));
        File.Delete(path);
    }
}

public class ApiTests : IClassFixture<WebApplicationFactory<Program>>
{
    readonly WebApplicationFactory<Program> _factory;
    public ApiTests(WebApplicationFactory<Program> factory) => _factory = factory;

    [Fact]
    public async Task Health_info_scan_and_evidence_work()
    {
        var c = _factory.CreateClient();
        Assert.True((await c.GetAsync("/health")).IsSuccessStatusCode);
        var info = JsonDocument.Parse(await c.GetStringAsync("/api/info"));
        Assert.Equal(14, info.RootElement.GetProperty("types").GetArrayLength());

        var bytes = System.Text.Encoding.UTF8.GetBytes(string.Concat(Enumerable.Repeat("Hello forensic world, this is plain text.\n", 100)));
        var form = new MultipartFormDataContent();
        var file = new ByteArrayContent(bytes);
        file.Headers.ContentType = new MediaTypeHeaderValue("application/octet-stream");
        form.Add(file, "file", "notes.txt");
        var res = await c.PostAsync("/api/scan", form);
        Assert.True(res.IsSuccessStatusCode, await res.Content.ReadAsStringAsync());
        var scan = JsonDocument.Parse(await res.Content.ReadAsStringAsync()).RootElement;
        Assert.Equal((bytes.Length + 511) / 512, scan.GetProperty("blocks_scanned").GetInt32());

        var ev = JsonDocument.Parse(await c.GetStringAsync("/api/evidence")).RootElement;
        Assert.Equal(84, ev.GetProperty("blocks").GetInt32());
        Assert.True(ev.GetProperty("right").GetInt32() > ev.GetProperty("magic_right").GetInt32());
    }
}
