using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.Serialization;
using MessagePack.Formatters;

namespace MessagePack.Resolvers
{
    // Unity IL2CPP does not support System.Reflection.Emit. MessagePack's
    // StandardResolver builds object/enum formatters with Reflection.Emit and
    // therefore fails on Android IL2CPP (ChaListControl.LoadListInfo is the
    // first visible casualty). This resolver keeps the safe built-in and
    // generic formatters and replaces only the Emit-based formatters.
    public sealed class Il2CppResolver : IFormatterResolver
    {
        private static readonly IFormatterResolver[] Resolvers = new IFormatterResolver[]
        {
            BuiltinResolver.Instance,
            MessagePack.Unity.UnityResolver.Instance,
            DynamicGenericResolver.Instance,
            ReflectionEnumResolver.Instance,
            ReflectionObjectResolver.Instance,
            PrimitiveObjectResolver.Instance
        };

        public static readonly Il2CppResolver Instance = new Il2CppResolver();

        private Il2CppResolver()
        {
        }

        private static class FormatterCache<T>
        {
            public static readonly IMessagePackFormatter<T> Formatter = Resolve();

            private static IMessagePackFormatter<T> Resolve()
            {
                for (int i = 0; i < Resolvers.Length; i++)
                {
                    IMessagePackFormatter<T> formatter = Resolvers[i].GetFormatter<T>();
                    if (formatter != null)
                    {
                        return formatter;
                    }
                }
                return null;
            }
        }

        public IMessagePackFormatter<T> GetFormatter<T>()
        {
            return FormatterCache<T>.Formatter;
        }
    }

    public sealed class ReflectionEnumResolver : IFormatterResolver
    {
        public static readonly ReflectionEnumResolver Instance = new ReflectionEnumResolver();

        private ReflectionEnumResolver()
        {
        }

        private static class FormatterCache<T>
        {
            public static readonly IMessagePackFormatter<T> Formatter = typeof(T).IsEnum
                ? (IMessagePackFormatter<T>)Activator.CreateInstance(typeof(ReflectionEnumFormatter<>).MakeGenericType(typeof(T)))
                : null;
        }

        public IMessagePackFormatter<T> GetFormatter<T>()
        {
            return FormatterCache<T>.Formatter;
        }
    }

    internal sealed class ReflectionEnumFormatter<T> : IMessagePackFormatter<T> where T : struct
    {
        public int Serialize(ref byte[] bytes, int offset, T value, IFormatterResolver formatterResolver)
        {
            return MessagePackBinary.WriteInt64(ref bytes, offset, Convert.ToInt64(value));
        }

        public T Deserialize(byte[] bytes, int offset, IFormatterResolver formatterResolver, out int readSize)
        {
            long value = MessagePackBinary.ReadInt64(bytes, offset, out readSize);
            return (T)Enum.ToObject(typeof(T), value);
        }
    }

    public sealed class ReflectionObjectResolver : IFormatterResolver
    {
        public static readonly ReflectionObjectResolver Instance = new ReflectionObjectResolver();

        private ReflectionObjectResolver()
        {
        }

        private static class FormatterCache<T>
        {
            public static readonly IMessagePackFormatter<T> Formatter = Build();

            private static IMessagePackFormatter<T> Build()
            {
                Type type = typeof(T);
                MessagePackObjectAttribute attribute = type.GetCustomAttribute<MessagePackObjectAttribute>(true);
                if (attribute == null || !attribute.KeyAsPropertyName)
                {
                    return null;
                }
                return (IMessagePackFormatter<T>)Activator.CreateInstance(typeof(ReflectionObjectFormatter<>).MakeGenericType(type));
            }
        }

        public IMessagePackFormatter<T> GetFormatter<T>()
        {
            return FormatterCache<T>.Formatter;
        }
    }

    internal sealed class ReflectionObjectFormatter<T> : IMessagePackFormatter<T>
    {
        private sealed class Member
        {
            public string Name;
            public PropertyInfo Property;
            public FieldInfo Field;
            public Type Type;
            public object Formatter;
            public MethodInfo Serialize;
            public MethodInfo Deserialize;

            public object GetValue(object target)
            {
                return Property != null ? Property.GetValue(target) : Field.GetValue(target);
            }

            public void SetValue(object target, object value)
            {
                if (Property != null)
                {
                    Property.SetValue(target, value);
                }
                else
                {
                    Field.SetValue(target, value);
                }
            }
        }

        private static readonly MethodInfo GetFormatterMethod = typeof(FormatterResolverExtensions)
            .GetMethod("GetFormatterWithVerify", BindingFlags.Public | BindingFlags.Static);

        private static readonly Member[] Members = BuildMembers();

        public int Serialize(ref byte[] bytes, int offset, T value, IFormatterResolver formatterResolver)
        {
            if (value == null)
            {
                return MessagePackBinary.WriteNil(ref bytes, offset);
            }
            int start = offset;
            offset += MessagePackBinary.WriteMapHeader(ref bytes, offset, Members.Length);
            for (int i = 0; i < Members.Length; i++)
            {
                Member member = Members[i];
                offset += MessagePackBinary.WriteString(ref bytes, offset, member.Name);
                object memberValue = member.GetValue(value);
                if (memberValue == null && !member.Type.IsValueType)
                {
                    offset += MessagePackBinary.WriteNil(ref bytes, offset);
                }
                else
                {
                    object[] args = new object[] { bytes, offset, memberValue, formatterResolver };
                    int written = (int)member.Serialize.Invoke(member.Formatter, args);
                    bytes = (byte[])args[0];
                    offset += written;
                }
            }
            return offset - start;
        }

        public T Deserialize(byte[] bytes, int offset, IFormatterResolver formatterResolver, out int readSize)
        {
            if (MessagePackBinary.IsNil(bytes, offset))
            {
                readSize = 1;
                return default(T);
            }
            int start = offset;
            int count = MessagePackBinary.ReadMapHeader(bytes, offset, out readSize);
            offset += readSize;
            T value = (T)Activator.CreateInstance(typeof(T), true);
            for (int i = 0; i < count; i++)
            {
                string name = MessagePackBinary.ReadString(bytes, offset, out readSize);
                offset += readSize;
                Member member = FindMember(name);
                if (member == null)
                {
                    offset += MessagePackBinary.ReadNextBlock(bytes, offset);
                    continue;
                }
                object[] args = new object[] { bytes, offset, formatterResolver, 0 };
                object memberValue = member.Deserialize.Invoke(member.Formatter, args);
                int memberReadSize = (int)args[3];
                offset += memberReadSize;
                member.SetValue(value, memberValue);
            }
            readSize = offset - start;
            return value;
        }

        private static Member FindMember(string name)
        {
            for (int i = 0; i < Members.Length; i++)
            {
                if (Members[i].Name == name)
                {
                    return Members[i];
                }
            }
            return null;
        }

        private static Member[] BuildMembers()
        {
            List<Member> members = new List<Member>();
            Type type = typeof(T);
            PropertyInfo[] properties = type.GetProperties(BindingFlags.Public | BindingFlags.Instance);
            for (int i = 0; i < properties.Length; i++)
            {
                PropertyInfo property = properties[i];
                if (property.GetIndexParameters().Length != 0
                    || property.GetCustomAttribute<IgnoreMemberAttribute>(true) != null
                    || property.GetCustomAttribute<IgnoreDataMemberAttribute>(true) != null)
                {
                    continue;
                }
                MethodInfo getter = property.GetGetMethod();
                MethodInfo setter = property.GetSetMethod();
                if (getter == null || setter == null)
                {
                    continue;
                }
                Member member = new Member();
                member.Name = property.Name;
                member.Property = property;
                member.Type = property.PropertyType;
                BindFormatter(member);
                members.Add(member);
            }
            FieldInfo[] fields = type.GetFields(BindingFlags.Public | BindingFlags.Instance);
            for (int i = 0; i < fields.Length; i++)
            {
                FieldInfo field = fields[i];
                if (field.IsInitOnly || field.IsLiteral
                    || field.GetCustomAttribute<IgnoreMemberAttribute>(true) != null
                    || field.GetCustomAttribute<IgnoreDataMemberAttribute>(true) != null
                    || field.GetCustomAttribute<System.Runtime.CompilerServices.CompilerGeneratedAttribute>(true) != null)
                {
                    continue;
                }
                Member member = new Member();
                member.Name = field.Name;
                member.Field = field;
                member.Type = field.FieldType;
                BindFormatter(member);
                members.Add(member);
            }
            return members.ToArray();
        }

        private static void BindFormatter(Member member)
        {
            MethodInfo generic = GetFormatterMethod.MakeGenericMethod(member.Type);
            object formatter = generic.Invoke(null, new object[] { Il2CppResolver.Instance });
            if (formatter == null)
            {
                throw new FormatterNotRegisteredException(member.Type.FullName + " is not registered by the IL2CPP MessagePack resolver");
            }
            member.Formatter = formatter;
            member.Serialize = formatter.GetType().GetMethod("Serialize");
            member.Deserialize = formatter.GetType().GetMethod("Deserialize");
        }
    }
}
