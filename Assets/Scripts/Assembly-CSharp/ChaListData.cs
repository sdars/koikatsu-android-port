using System.Collections.Generic;
using System.IO;
using MessagePack;

[MessagePackObject(true)]
public class ChaListData
{
	[IgnoreMember]
	public static readonly string ChaListDataMark = "【ChaListData】";

	public string mark { get; set; }

	public int categoryNo { get; set; }

	public int distributionNo { get; set; }

	public string filePath { get; set; }

	public List<string> lstKey { get; set; }

	public Dictionary<int, List<string>> dictList { get; set; }

	[IgnoreMember]
	public string fileName
	{
		get
		{
			return Path.GetFileName(filePath);
		}
	}

	public ChaListData()
	{
		mark = string.Empty;
		categoryNo = 0;
		distributionNo = 0;
		filePath = string.Empty;
		lstKey = new List<string>();
		dictList = new Dictionary<int, List<string>>();
	}

	// MessagePack's generated formatter uses Reflection.Emit, which IL2CPP does
	// not provide. ChaListData is a stable, small map format and is the first
	// MessagePack object loaded at startup, so decode it directly instead.
	public static ChaListData Deserialize(byte[] bytes)
	{
		if (bytes == null || bytes.Length == 0)
		{
			return null;
		}
		int offset = 0;
		int readSize;
		ChaListData data = new ChaListData();
		int count = MessagePackBinary.ReadMapHeader(bytes, offset, out readSize);
		offset += readSize;
		for (int i = 0; i < count; i++)
		{
			string key = MessagePackBinary.ReadString(bytes, offset, out readSize);
			offset += readSize;
			switch (key)
			{
			case "mark":
				data.mark = ReadNullableString(bytes, ref offset);
				break;
			case "categoryNo":
				data.categoryNo = MessagePackBinary.ReadInt32(bytes, offset, out readSize);
				offset += readSize;
				break;
			case "distributionNo":
				data.distributionNo = MessagePackBinary.ReadInt32(bytes, offset, out readSize);
				offset += readSize;
				break;
			case "filePath":
				data.filePath = ReadNullableString(bytes, ref offset);
				break;
			case "lstKey":
				data.lstKey = ReadStringList(bytes, ref offset);
				break;
			case "dictList":
				data.dictList = ReadDictList(bytes, ref offset);
				break;
			default:
				offset += MessagePackBinary.ReadNextBlock(bytes, offset);
				break;
			}
		}
		return data;
	}

	private static string ReadNullableString(byte[] bytes, ref int offset)
	{
		if (MessagePackBinary.IsNil(bytes, offset))
		{
			offset++;
			return string.Empty;
		}
		int readSize;
		string value = MessagePackBinary.ReadString(bytes, offset, out readSize);
		offset += readSize;
		return value ?? string.Empty;
	}

	private static List<string> ReadStringList(byte[] bytes, ref int offset)
	{
		int readSize;
		int count = MessagePackBinary.ReadArrayHeader(bytes, offset, out readSize);
		offset += readSize;
		List<string> list = new List<string>(count);
		for (int i = 0; i < count; i++)
		{
			if (MessagePackBinary.IsNil(bytes, offset))
			{
				offset++;
				list.Add(string.Empty);
			}
			else
			{
				list.Add(MessagePackBinary.ReadString(bytes, offset, out readSize));
				offset += readSize;
			}
		}
		return list;
	}

	private static Dictionary<int, List<string>> ReadDictList(byte[] bytes, ref int offset)
	{
		int readSize;
		int count = MessagePackBinary.ReadMapHeader(bytes, offset, out readSize);
		offset += readSize;
		Dictionary<int, List<string>> dict = new Dictionary<int, List<string>>(count);
		for (int i = 0; i < count; i++)
		{
			int id = MessagePackBinary.ReadInt32(bytes, offset, out readSize);
			offset += readSize;
			dict[id] = ReadStringList(bytes, ref offset);
		}
		return dict;
	}

	public Dictionary<string, string> GetInfoAll(int id)
	{
		List<string> value = null;
		if (!dictList.TryGetValue(id, out value))
		{
			return null;
		}
		Dictionary<string, string> dictionary = new Dictionary<string, string>();
		int count = lstKey.Count;
		if (value.Count != count)
		{
			return null;
		}
		for (int i = 0; i < count; i++)
		{
			dictionary[lstKey[i]] = value[i];
		}
		return dictionary;
	}

	public string GetInfo(int id, string key)
	{
		List<string> value = null;
		if (!dictList.TryGetValue(id, out value))
		{
			return string.Empty;
		}
		int num = lstKey.IndexOf(key);
		if (num == -1)
		{
			return string.Empty;
		}
		int count = lstKey.Count;
		if (value.Count != count)
		{
			return null;
		}
		return value[num];
	}
}
