using System;
using System.IO;

class TestDllRunner
{
    static void Main()
    {
        int result = TestDll.plus(3, 5);

        Console.WriteLine("DLL plus(3, 5) 결과: " + result);

        if (result != 8)
        {
            Console.WriteLine("[FAIL] DLL 호출 검증 실패");
            Environment.Exit(1);
        }

        string directory = Path.Combine(
            Path.GetTempPath(), "toughprogress_bas"
        );

        Directory.CreateDirectory(directory);

        string markerPath = Path.Combine(
            directory, "dll_test_result.json"
        );

        string json =
            "{\n" +
            "  \"module\": \"TEST_DLL\",\n" +
            "  \"execution_mode\": \"independent_test\",\n" +
            "  \"function\": \"plus\",\n" +
            "  \"result\": 8,\n" +
            "  \"status\": \"success\",\n" +
            "  \"safe_mode\": true\n" +
            "}\n";

        File.WriteAllText(markerPath, json);

        Console.WriteLine("[SUCCESS] DLL 호출 성공");
        Console.WriteLine("마커 파일: " + markerPath);
    }
}