//region block: polyfills
if (typeof Math.imul === 'undefined') {
  Math.imul = function imul(a, b) {
    return (a & 4.29490176E9) * (b & 65535) + (a & 65535) * (b | 0) | 0;
  };
}
if (typeof ArrayBuffer.isView === 'undefined') {
  ArrayBuffer.isView = function (a) {
    return a != null && a.__proto__ != null && a.__proto__.__proto__ === Int8Array.prototype.__proto__;
  };
}
if (typeof Array.prototype.fill === 'undefined') {
  // Polyfill from https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Array/fill#Polyfill
  Object.defineProperty(Array.prototype, 'fill', {value: function (value) {
    // Steps 1-2.
    if (this == null) {
      throw new TypeError('this is null or not defined');
    }
    var O = Object(this); // Steps 3-5.
    var len = O.length >>> 0; // Steps 6-7.
    var start = arguments[1];
    var relativeStart = start >> 0; // Step 8.
    var k = relativeStart < 0 ? Math.max(len + relativeStart, 0) : Math.min(relativeStart, len); // Steps 9-10.
    var end = arguments[2];
    var relativeEnd = end === undefined ? len : end >> 0; // Step 11.
    var finalValue = relativeEnd < 0 ? Math.max(len + relativeEnd, 0) : Math.min(relativeEnd, len); // Step 12.
    while (k < finalValue) {
      O[k] = value;
      k++;
    }
    ; // Step 13.
    return O;
  }});
}
[Int8Array, Int16Array, Uint16Array, Int32Array, Float32Array, Float64Array].forEach(function (TypedArray) {
  if (typeof TypedArray.prototype.fill === 'undefined') {
    Object.defineProperty(TypedArray.prototype, 'fill', {value: Array.prototype.fill});
  }
});
if (typeof Math.clz32 === 'undefined') {
  Math.clz32 = function (log, LN2) {
    return function (x) {
      var asUint = x >>> 0;
      if (asUint === 0) {
        return 32;
      }
      return 31 - (log(asUint) / LN2 | 0) | 0; // the "| 0" acts like math.floor
    };
  }(Math.log, Math.LN2);
}
//endregion
var resolution = function (_) {
  'use strict';
  //region block: imports
  var imul = Math.imul;
  var isView = ArrayBuffer.isView;
  var clz32 = Math.clz32;
  //endregion
  //region block: pre-declaration
  initMetadataForInterface(CharSequence, 'CharSequence');
  initMetadataForInterface(Comparable, 'Comparable');
  initMetadataForClass(Number_0, 'Number');
  initMetadataForClass(Char, 'Char', VOID, VOID, [Comparable]);
  initMetadataForInterface(Collection, 'Collection');
  initMetadataForInterface(KtList, 'List', VOID, VOID, [Collection]);
  initMetadataForInterface(Entry, 'Entry');
  initMetadataForInterface(KtMap, 'Map');
  initMetadataForInterface(KtSet, 'Set', VOID, VOID, [Collection]);
  initMetadataForCompanion(Companion);
  initMetadataForClass(Long, 'Long', VOID, Number_0, [Number_0, Comparable]);
  initMetadataForInterface(FunctionAdapter, 'FunctionAdapter');
  initMetadataForInterface(Comparator, 'Comparator');
  initMetadataForObject(Unit, 'Unit');
  initMetadataForClass(AbstractCollection, 'AbstractCollection', VOID, VOID, [Collection]);
  initMetadataForClass(AbstractMutableCollection, 'AbstractMutableCollection', VOID, AbstractCollection, [AbstractCollection, Collection]);
  initMetadataForClass(IteratorImpl, 'IteratorImpl');
  initMetadataForClass(ListIteratorImpl, 'ListIteratorImpl', VOID, IteratorImpl);
  initMetadataForClass(AbstractMutableList, 'AbstractMutableList', VOID, AbstractMutableCollection, [AbstractMutableCollection, KtList, Collection]);
  initMetadataForClass(AbstractMap, 'AbstractMap', VOID, VOID, [KtMap]);
  initMetadataForClass(AbstractMutableMap, 'AbstractMutableMap', VOID, AbstractMap, [AbstractMap, KtMap]);
  initMetadataForClass(AbstractMutableSet, 'AbstractMutableSet', VOID, AbstractMutableCollection, [AbstractMutableCollection, KtSet, Collection]);
  initMetadataForCompanion(Companion_0);
  initMetadataForInterface(RandomAccess, 'RandomAccess');
  initMetadataForClass(ArrayList, 'ArrayList', ArrayList_init_$Create$, AbstractMutableList, [AbstractMutableList, KtList, Collection, RandomAccess]);
  initMetadataForClass(HashMap, 'HashMap', HashMap_init_$Create$, AbstractMutableMap, [AbstractMutableMap, KtMap]);
  initMetadataForClass(HashMapEntrySetBase, 'HashMapEntrySetBase', VOID, AbstractMutableSet, [KtSet, Collection, AbstractMutableSet]);
  initMetadataForClass(HashMapEntrySet, 'HashMapEntrySet', VOID, HashMapEntrySetBase);
  initMetadataForCompanion(Companion_1);
  initMetadataForClass(Itr, 'Itr');
  initMetadataForClass(EntriesItr, 'EntriesItr', VOID, Itr);
  initMetadataForClass(EntryRef, 'EntryRef', VOID, VOID, [Entry]);
  function containsAllEntries(m) {
    var tmp$ret$0;
    $l$block_0: {
      // Inline function 'kotlin.collections.all' call
      var tmp;
      if (isInterface(m, Collection)) {
        tmp = m.isEmpty_y1axqb_k$();
      } else {
        tmp = false;
      }
      if (tmp) {
        tmp$ret$0 = true;
        break $l$block_0;
      }
      var _iterator__ex2g4s = m.iterator_jk1svi_k$();
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var element = _iterator__ex2g4s.next_20eer_k$();
        // Inline function 'kotlin.js.unsafeCast' call
        // Inline function 'kotlin.js.asDynamic' call
        var entry = element;
        var tmp_0;
        if (!(entry == null) ? isInterface(entry, Entry) : false) {
          tmp_0 = this.containsOtherEntry_yvdc55_k$(entry);
        } else {
          tmp_0 = false;
        }
        if (!tmp_0) {
          tmp$ret$0 = false;
          break $l$block_0;
        }
      }
      tmp$ret$0 = true;
    }
    return tmp$ret$0;
  }
  initMetadataForInterface(InternalMap, 'InternalMap');
  initMetadataForClass(InternalHashMap, 'InternalHashMap', InternalHashMap_init_$Create$, VOID, [InternalMap]);
  initMetadataForClass(LinkedHashMap, 'LinkedHashMap', LinkedHashMap_init_$Create$, HashMap, [HashMap, KtMap]);
  initMetadataForClass(Exception, 'Exception', Exception_init_$Create$, Error);
  initMetadataForClass(RuntimeException, 'RuntimeException', RuntimeException_init_$Create$, Exception);
  initMetadataForClass(UnsupportedOperationException, 'UnsupportedOperationException', UnsupportedOperationException_init_$Create$, RuntimeException);
  initMetadataForClass(IllegalStateException, 'IllegalStateException', IllegalStateException_init_$Create$, RuntimeException);
  initMetadataForClass(IllegalArgumentException, 'IllegalArgumentException', IllegalArgumentException_init_$Create$, RuntimeException);
  initMetadataForClass(NoSuchElementException, 'NoSuchElementException', NoSuchElementException_init_$Create$, RuntimeException);
  initMetadataForClass(IndexOutOfBoundsException, 'IndexOutOfBoundsException', IndexOutOfBoundsException_init_$Create$, RuntimeException);
  initMetadataForClass(ConcurrentModificationException, 'ConcurrentModificationException', ConcurrentModificationException_init_$Create$, RuntimeException);
  initMetadataForClass(ArithmeticException, 'ArithmeticException', ArithmeticException_init_$Create$, RuntimeException);
  initMetadataForClass(NullPointerException, 'NullPointerException', NullPointerException_init_$Create$, RuntimeException);
  initMetadataForClass(ClassCastException, 'ClassCastException', ClassCastException_init_$Create$, RuntimeException);
  initMetadataForClass(KClassImpl, 'KClassImpl');
  initMetadataForClass(PrimitiveKClassImpl, 'PrimitiveKClassImpl', VOID, KClassImpl);
  initMetadataForObject(NothingKClassImpl, 'NothingKClassImpl', VOID, KClassImpl);
  initMetadataForClass(StringBuilder, 'StringBuilder', StringBuilder_init_$Create$_0, VOID, [CharSequence]);
  initMetadataForClass(sam$kotlin_Comparator$0, 'sam$kotlin_Comparator$0', VOID, VOID, [Comparator, FunctionAdapter]);
  initMetadataForCompanion(Companion_2);
  initMetadataForCompanion(Companion_3);
  initMetadataForCompanion(Companion_4);
  initMetadataForObject(EmptyList, 'EmptyList', VOID, VOID, [KtList, RandomAccess]);
  initMetadataForObject(EmptyIterator, 'EmptyIterator');
  initMetadataForObject(EmptyMap, 'EmptyMap', VOID, VOID, [KtMap]);
  initMetadataForClass(IntIterator, 'IntIterator');
  initMetadataForObject(EmptySet, 'EmptySet', VOID, VOID, [KtSet]);
  initMetadataForCompanion(Companion_5);
  initMetadataForClass(IntProgression, 'IntProgression');
  initMetadataForClass(IntRange, 'IntRange', VOID, IntProgression);
  initMetadataForClass(IntProgressionIterator, 'IntProgressionIterator', VOID, IntIterator);
  initMetadataForCompanion(Companion_6);
  initMetadataForClass(ClosedDoubleRange, 'ClosedDoubleRange');
  initMetadataForClass(Pair, 'Pair');
  initMetadataForClass(sam$kotlin_Comparator$0_0, 'sam$kotlin_Comparator$0', VOID, VOID, [Comparator, FunctionAdapter]);
  initMetadataForObject(Api, 'Api');
  initMetadataForObject(Features, 'Features');
  initMetadataForClass(Obj, 'Obj', Obj, LinkedHashMap);
  initMetadataForClass(Arr, 'Arr', Arr, ArrayList);
  initMetadataForObject(Json, 'Json');
  initMetadataForClass(LogisticModel, 'LogisticModel');
  initMetadataForObject(Logistic, 'Logistic');
  initMetadataForClass(sam$kotlin_Comparator$0_1, 'sam$kotlin_Comparator$0', VOID, VOID, [Comparator, FunctionAdapter]);
  initMetadataForObject(Metrics, 'Metrics');
  initMetadataForClass(Rng, 'Rng');
  initMetadataForClass(Person, 'Person');
  initMetadataForClass(Life, 'Life');
  initMetadataForCompanion(Companion_7);
  initMetadataForClass(World, 'World');
  initMetadataForObject(Sim, 'Sim');
  initMetadataForObject(TrainedModel, 'TrainedModel');
  //endregion
  function CharSequence() {
  }
  function Comparable() {
  }
  function Number_0() {
  }
  function indexOf(_this__u8e3s4, element) {
    var inductionVariable = 0;
    var last = _this__u8e3s4.length - 1 | 0;
    if (inductionVariable <= last)
      do {
        var index = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        if (element === _this__u8e3s4[index]) {
          return index;
        }
      }
       while (inductionVariable <= last);
    return -1;
  }
  function get_indices(_this__u8e3s4) {
    return new IntRange(0, get_lastIndex(_this__u8e3s4));
  }
  function joinToString(_this__u8e3s4, separator, prefix, postfix, limit, truncated, transform) {
    separator = separator === VOID ? ', ' : separator;
    prefix = prefix === VOID ? '' : prefix;
    postfix = postfix === VOID ? '' : postfix;
    limit = limit === VOID ? -1 : limit;
    truncated = truncated === VOID ? '...' : truncated;
    transform = transform === VOID ? null : transform;
    return joinTo(_this__u8e3s4, StringBuilder_init_$Create$_0(), separator, prefix, postfix, limit, truncated, transform).toString();
  }
  function toList(_this__u8e3s4) {
    switch (_this__u8e3s4.length) {
      case 0:
        return emptyList();
      case 1:
        return listOf(_this__u8e3s4[0]);
      default:
        return toMutableList(_this__u8e3s4);
    }
  }
  function joinToString_0(_this__u8e3s4, separator, prefix, postfix, limit, truncated, transform) {
    separator = separator === VOID ? ', ' : separator;
    prefix = prefix === VOID ? '' : prefix;
    postfix = postfix === VOID ? '' : postfix;
    limit = limit === VOID ? -1 : limit;
    truncated = truncated === VOID ? '...' : truncated;
    transform = transform === VOID ? null : transform;
    return joinTo_0(_this__u8e3s4, StringBuilder_init_$Create$_0(), separator, prefix, postfix, limit, truncated, transform).toString();
  }
  function get_lastIndex(_this__u8e3s4) {
    return _this__u8e3s4.length - 1 | 0;
  }
  function joinTo(_this__u8e3s4, buffer, separator, prefix, postfix, limit, truncated, transform) {
    separator = separator === VOID ? ', ' : separator;
    prefix = prefix === VOID ? '' : prefix;
    postfix = postfix === VOID ? '' : postfix;
    limit = limit === VOID ? -1 : limit;
    truncated = truncated === VOID ? '...' : truncated;
    transform = transform === VOID ? null : transform;
    buffer.append_jgojdo_k$(prefix);
    var count = 0;
    var inductionVariable = 0;
    var last = _this__u8e3s4.length;
    $l$loop: while (inductionVariable < last) {
      var element = _this__u8e3s4[inductionVariable];
      inductionVariable = inductionVariable + 1 | 0;
      count = count + 1 | 0;
      if (count > 1) {
        buffer.append_jgojdo_k$(separator);
      }
      if (limit < 0 || count <= limit) {
        if (!(transform == null))
          buffer.append_jgojdo_k$(transform(element));
        else
          buffer.append_jgojdo_k$(element.toString());
      } else
        break $l$loop;
    }
    if (limit >= 0 && count > limit) {
      buffer.append_jgojdo_k$(truncated);
    }
    buffer.append_jgojdo_k$(postfix);
    return buffer;
  }
  function toMutableList(_this__u8e3s4) {
    var list = ArrayList_init_$Create$_0(_this__u8e3s4.length);
    var inductionVariable = 0;
    var last = _this__u8e3s4.length;
    while (inductionVariable < last) {
      var item = _this__u8e3s4[inductionVariable];
      inductionVariable = inductionVariable + 1 | 0;
      list.add_utx5q5_k$(item);
    }
    return list;
  }
  function joinTo_0(_this__u8e3s4, buffer, separator, prefix, postfix, limit, truncated, transform) {
    separator = separator === VOID ? ', ' : separator;
    prefix = prefix === VOID ? '' : prefix;
    postfix = postfix === VOID ? '' : postfix;
    limit = limit === VOID ? -1 : limit;
    truncated = truncated === VOID ? '...' : truncated;
    transform = transform === VOID ? null : transform;
    buffer.append_jgojdo_k$(prefix);
    var count = 0;
    var inductionVariable = 0;
    var last = _this__u8e3s4.length;
    $l$loop: while (inductionVariable < last) {
      var element = _this__u8e3s4[inductionVariable];
      inductionVariable = inductionVariable + 1 | 0;
      count = count + 1 | 0;
      if (count > 1) {
        buffer.append_jgojdo_k$(separator);
      }
      if (limit < 0 || count <= limit) {
        if (!(transform == null))
          buffer.append_jgojdo_k$(transform(element));
        else
          buffer.append_jgojdo_k$(element.toString());
      } else
        break $l$loop;
    }
    if (limit >= 0 && count > limit) {
      buffer.append_jgojdo_k$(truncated);
    }
    buffer.append_jgojdo_k$(postfix);
    return buffer;
  }
  function indexOf_0(_this__u8e3s4, element) {
    if (element == null) {
      var inductionVariable = 0;
      var last = _this__u8e3s4.length - 1 | 0;
      if (inductionVariable <= last)
        do {
          var index = inductionVariable;
          inductionVariable = inductionVariable + 1 | 0;
          if (_this__u8e3s4[index] == null) {
            return index;
          }
        }
         while (inductionVariable <= last);
    } else {
      var inductionVariable_0 = 0;
      var last_0 = _this__u8e3s4.length - 1 | 0;
      if (inductionVariable_0 <= last_0)
        do {
          var index_0 = inductionVariable_0;
          inductionVariable_0 = inductionVariable_0 + 1 | 0;
          if (equals(element, _this__u8e3s4[index_0])) {
            return index_0;
          }
        }
         while (inductionVariable_0 <= last_0);
    }
    return -1;
  }
  function get_lastIndex_0(_this__u8e3s4) {
    return _this__u8e3s4.length - 1 | 0;
  }
  function joinToString_1(_this__u8e3s4, separator, prefix, postfix, limit, truncated, transform) {
    separator = separator === VOID ? ', ' : separator;
    prefix = prefix === VOID ? '' : prefix;
    postfix = postfix === VOID ? '' : postfix;
    limit = limit === VOID ? -1 : limit;
    truncated = truncated === VOID ? '...' : truncated;
    transform = transform === VOID ? null : transform;
    return joinTo_1(_this__u8e3s4, StringBuilder_init_$Create$_0(), separator, prefix, postfix, limit, truncated, transform).toString();
  }
  function joinTo_1(_this__u8e3s4, buffer, separator, prefix, postfix, limit, truncated, transform) {
    separator = separator === VOID ? ', ' : separator;
    prefix = prefix === VOID ? '' : prefix;
    postfix = postfix === VOID ? '' : postfix;
    limit = limit === VOID ? -1 : limit;
    truncated = truncated === VOID ? '...' : truncated;
    transform = transform === VOID ? null : transform;
    buffer.append_jgojdo_k$(prefix);
    var count = 0;
    var inductionVariable = 0;
    var last = _this__u8e3s4.length;
    $l$loop: while (inductionVariable < last) {
      var element = _this__u8e3s4[inductionVariable];
      inductionVariable = inductionVariable + 1 | 0;
      count = count + 1 | 0;
      if (count > 1) {
        buffer.append_jgojdo_k$(separator);
      }
      if (limit < 0 || count <= limit) {
        appendElement(buffer, element, transform);
      } else
        break $l$loop;
    }
    if (limit >= 0 && count > limit) {
      buffer.append_jgojdo_k$(truncated);
    }
    buffer.append_jgojdo_k$(postfix);
    return buffer;
  }
  function joinToString_2(_this__u8e3s4, separator, prefix, postfix, limit, truncated, transform) {
    separator = separator === VOID ? ', ' : separator;
    prefix = prefix === VOID ? '' : prefix;
    postfix = postfix === VOID ? '' : postfix;
    limit = limit === VOID ? -1 : limit;
    truncated = truncated === VOID ? '...' : truncated;
    transform = transform === VOID ? null : transform;
    return joinTo_2(_this__u8e3s4, StringBuilder_init_$Create$_0(), separator, prefix, postfix, limit, truncated, transform).toString();
  }
  function joinTo_2(_this__u8e3s4, buffer, separator, prefix, postfix, limit, truncated, transform) {
    separator = separator === VOID ? ', ' : separator;
    prefix = prefix === VOID ? '' : prefix;
    postfix = postfix === VOID ? '' : postfix;
    limit = limit === VOID ? -1 : limit;
    truncated = truncated === VOID ? '...' : truncated;
    transform = transform === VOID ? null : transform;
    buffer.append_jgojdo_k$(prefix);
    var count = 0;
    var _iterator__ex2g4s = _this__u8e3s4.iterator_jk1svi_k$();
    $l$loop: while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var element = _iterator__ex2g4s.next_20eer_k$();
      count = count + 1 | 0;
      if (count > 1) {
        buffer.append_jgojdo_k$(separator);
      }
      if (limit < 0 || count <= limit) {
        appendElement(buffer, element, transform);
      } else
        break $l$loop;
    }
    if (limit >= 0 && count > limit) {
      buffer.append_jgojdo_k$(truncated);
    }
    buffer.append_jgojdo_k$(postfix);
    return buffer;
  }
  function take(_this__u8e3s4, n) {
    // Inline function 'kotlin.require' call
    if (!(n >= 0)) {
      var message = 'Requested element count ' + n + ' is less than zero.';
      throw IllegalArgumentException_init_$Create$_0(toString_1(message));
    }
    if (n === 0)
      return emptyList();
    if (isInterface(_this__u8e3s4, Collection)) {
      if (n >= _this__u8e3s4.get_size_woubt6_k$())
        return toList_0(_this__u8e3s4);
      if (n === 1)
        return listOf(first(_this__u8e3s4));
    }
    var count = 0;
    var list = ArrayList_init_$Create$_0(n);
    var _iterator__ex2g4s = _this__u8e3s4.iterator_jk1svi_k$();
    $l$loop: while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var item = _iterator__ex2g4s.next_20eer_k$();
      list.add_utx5q5_k$(item);
      count = count + 1 | 0;
      if (count === n)
        break $l$loop;
    }
    return optimizeReadOnlyList(list);
  }
  function takeLast(_this__u8e3s4, n) {
    // Inline function 'kotlin.require' call
    if (!(n >= 0)) {
      var message = 'Requested element count ' + n + ' is less than zero.';
      throw IllegalArgumentException_init_$Create$_0(toString_1(message));
    }
    if (n === 0)
      return emptyList();
    var size = _this__u8e3s4.get_size_woubt6_k$();
    if (n >= size)
      return toList_0(_this__u8e3s4);
    if (n === 1)
      return listOf(last(_this__u8e3s4));
    var list = ArrayList_init_$Create$_0(n);
    if (isInterface(_this__u8e3s4, RandomAccess)) {
      var inductionVariable = size - n | 0;
      if (inductionVariable < size)
        do {
          var index = inductionVariable;
          inductionVariable = inductionVariable + 1 | 0;
          list.add_utx5q5_k$(_this__u8e3s4.get_c1px32_k$(index));
        }
         while (inductionVariable < size);
    } else {
      // Inline function 'kotlin.collections.iterator' call
      var _iterator__ex2g4s = _this__u8e3s4.listIterator_70e65o_k$(size - n | 0);
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var item = _iterator__ex2g4s.next_20eer_k$();
        list.add_utx5q5_k$(item);
      }
    }
    return list;
  }
  function toList_0(_this__u8e3s4) {
    if (isInterface(_this__u8e3s4, Collection)) {
      var tmp;
      switch (_this__u8e3s4.get_size_woubt6_k$()) {
        case 0:
          tmp = emptyList();
          break;
        case 1:
          var tmp_0;
          if (isInterface(_this__u8e3s4, KtList)) {
            tmp_0 = _this__u8e3s4.get_c1px32_k$(0);
          } else {
            tmp_0 = _this__u8e3s4.iterator_jk1svi_k$().next_20eer_k$();
          }

          tmp = listOf(tmp_0);
          break;
        default:
          tmp = toMutableList_0(_this__u8e3s4);
          break;
      }
      return tmp;
    }
    return optimizeReadOnlyList(toMutableList_1(_this__u8e3s4));
  }
  function first(_this__u8e3s4) {
    if (isInterface(_this__u8e3s4, KtList))
      return first_0(_this__u8e3s4);
    else {
      var iterator = _this__u8e3s4.iterator_jk1svi_k$();
      if (!iterator.hasNext_bitz1p_k$())
        throw NoSuchElementException_init_$Create$_0('Collection is empty.');
      return iterator.next_20eer_k$();
    }
  }
  function sortedWith(_this__u8e3s4, comparator) {
    if (isInterface(_this__u8e3s4, Collection)) {
      if (_this__u8e3s4.get_size_woubt6_k$() <= 1)
        return toList_0(_this__u8e3s4);
      // Inline function 'kotlin.collections.toTypedArray' call
      var tmp = copyToArray(_this__u8e3s4);
      // Inline function 'kotlin.apply' call
      var this_0 = isArray(tmp) ? tmp : THROW_CCE();
      sortWith(this_0, comparator);
      return asList(this_0);
    }
    // Inline function 'kotlin.apply' call
    var this_1 = toMutableList_1(_this__u8e3s4);
    sortWith_0(this_1, comparator);
    return this_1;
  }
  function last(_this__u8e3s4) {
    if (_this__u8e3s4.isEmpty_y1axqb_k$())
      throw NoSuchElementException_init_$Create$_0('List is empty.');
    return _this__u8e3s4.get_c1px32_k$(get_lastIndex_1(_this__u8e3s4));
  }
  function toMutableList_0(_this__u8e3s4) {
    return ArrayList_init_$Create$_1(_this__u8e3s4);
  }
  function toMutableList_1(_this__u8e3s4) {
    if (isInterface(_this__u8e3s4, Collection))
      return toMutableList_0(_this__u8e3s4);
    return toCollection(_this__u8e3s4, ArrayList_init_$Create$());
  }
  function first_0(_this__u8e3s4) {
    if (_this__u8e3s4.isEmpty_y1axqb_k$())
      throw NoSuchElementException_init_$Create$_0('List is empty.');
    return _this__u8e3s4.get_c1px32_k$(0);
  }
  function toCollection(_this__u8e3s4, destination) {
    var _iterator__ex2g4s = _this__u8e3s4.iterator_jk1svi_k$();
    while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var item = _iterator__ex2g4s.next_20eer_k$();
      destination.add_utx5q5_k$(item);
    }
    return destination;
  }
  function until(_this__u8e3s4, to) {
    if (to <= -2147483648)
      return Companion_getInstance_5().EMPTY_1;
    return numberRangeToNumber(_this__u8e3s4, to - 1 | 0);
  }
  function coerceAtMost(_this__u8e3s4, maximumValue) {
    return _this__u8e3s4 > maximumValue ? maximumValue : _this__u8e3s4;
  }
  function coerceAtLeast(_this__u8e3s4, minimumValue) {
    return _this__u8e3s4 < minimumValue ? minimumValue : _this__u8e3s4;
  }
  function _Char___init__impl__6a9atx(value) {
    return value;
  }
  function _get_value__a43j40($this) {
    return $this;
  }
  function Char__compareTo_impl_ypi4mb($this, other) {
    return _get_value__a43j40($this) - _get_value__a43j40(other) | 0;
  }
  function Char__toInt_impl_vasixd($this) {
    return _get_value__a43j40($this);
  }
  function toString($this) {
    // Inline function 'kotlin.js.unsafeCast' call
    return String.fromCharCode(_get_value__a43j40($this));
  }
  function Char() {
  }
  function KtList() {
  }
  function Collection() {
  }
  function Entry() {
  }
  function KtMap() {
  }
  function KtSet() {
  }
  function toString_0(_this__u8e3s4) {
    var tmp1_elvis_lhs = _this__u8e3s4 == null ? null : toString_1(_this__u8e3s4);
    return tmp1_elvis_lhs == null ? 'null' : tmp1_elvis_lhs;
  }
  function Companion() {
    Companion_instance = this;
    this.MIN_VALUE_1 = new Long(0, -2147483648);
    this.MAX_VALUE_1 = new Long(-1, 2147483647);
    this.SIZE_BYTES_1 = 8;
    this.SIZE_BITS_1 = 64;
  }
  var Companion_instance;
  function Companion_getInstance() {
    if (Companion_instance == null)
      new Companion();
    return Companion_instance;
  }
  function Long(low, high) {
    Companion_getInstance();
    Number_0.call(this);
    this.low_1 = low;
    this.high_1 = high;
  }
  protoOf(Long).compareTo_222nlo_k$ = function (other) {
    return compare(this, other);
  };
  protoOf(Long).compareTo_hpufkf_k$ = function (other) {
    return this.compareTo_222nlo_k$(other instanceof Long ? other : THROW_CCE());
  };
  protoOf(Long).toString = function () {
    return toStringImpl(this, 10);
  };
  protoOf(Long).equals = function (other) {
    var tmp;
    if (other instanceof Long) {
      tmp = equalsLong(this, other);
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(Long).hashCode = function () {
    return hashCode(this);
  };
  protoOf(Long).valueOf = function () {
    return toNumber(this);
  };
  function abs(_this__u8e3s4) {
    var tmp;
    // Inline function 'kotlin.js.internal.isNegative' call
    if (_this__u8e3s4 < 0) {
      // Inline function 'kotlin.js.internal.unaryMinus' call
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.asDynamic' call
      tmp = -_this__u8e3s4;
    } else {
      tmp = _this__u8e3s4;
    }
    return tmp;
  }
  function implement(interfaces) {
    var maxSize = 1;
    var masks = [];
    var inductionVariable = 0;
    var last = interfaces.length;
    while (inductionVariable < last) {
      var i = interfaces[inductionVariable];
      inductionVariable = inductionVariable + 1 | 0;
      var currentSize = maxSize;
      var tmp0_elvis_lhs = i.prototype.$imask$;
      var imask = tmp0_elvis_lhs == null ? i.$imask$ : tmp0_elvis_lhs;
      if (!(imask == null)) {
        masks.push(imask);
        currentSize = imask.length;
      }
      var iid = i.$metadata$.iid;
      var tmp;
      if (iid == null) {
        tmp = null;
      } else {
        // Inline function 'kotlin.let' call
        tmp = bitMaskWith(iid);
      }
      var iidImask = tmp;
      if (!(iidImask == null)) {
        masks.push(iidImask);
        currentSize = Math.max(currentSize, iidImask.length);
      }
      if (currentSize > maxSize) {
        maxSize = currentSize;
      }
    }
    return compositeBitMask(maxSize, masks);
  }
  function bitMaskWith(activeBit) {
    var numberIndex = activeBit >> 5;
    var intArray = new Int32Array(numberIndex + 1 | 0);
    var positionInNumber = activeBit & 31;
    var numberWithSettledBit = 1 << positionInNumber;
    intArray[numberIndex] = intArray[numberIndex] | numberWithSettledBit;
    return intArray;
  }
  function compositeBitMask(capacity, masks) {
    var tmp = 0;
    var tmp_0 = new Int32Array(capacity);
    while (tmp < capacity) {
      var tmp_1 = tmp;
      var result = 0;
      var inductionVariable = 0;
      var last = masks.length;
      while (inductionVariable < last) {
        var mask = masks[inductionVariable];
        inductionVariable = inductionVariable + 1 | 0;
        if (tmp_1 < mask.length) {
          result = result | mask[tmp_1];
        }
      }
      tmp_0[tmp_1] = result;
      tmp = tmp + 1 | 0;
    }
    return tmp_0;
  }
  function isBitSet(_this__u8e3s4, possibleActiveBit) {
    var numberIndex = possibleActiveBit >> 5;
    if (numberIndex > _this__u8e3s4.length)
      return false;
    var positionInNumber = possibleActiveBit & 31;
    var numberWithSettledBit = 1 << positionInNumber;
    return !((_this__u8e3s4[numberIndex] & numberWithSettledBit) === 0);
  }
  function FunctionAdapter() {
  }
  function booleanArray(size) {
    var tmp0 = 'BooleanArray';
    // Inline function 'withType' call
    var array = fillArrayVal(Array(size), false);
    array.$type$ = tmp0;
    // Inline function 'kotlin.js.unsafeCast' call
    return array;
  }
  function fillArrayVal(array, initValue) {
    var inductionVariable = 0;
    var last = array.length - 1 | 0;
    if (inductionVariable <= last)
      do {
        var i = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        array[i] = initValue;
      }
       while (!(i === last));
    return array;
  }
  function get_buf() {
    _init_properties_bitUtils_kt__nfcg4k();
    return buf;
  }
  var buf;
  function get_bufFloat64() {
    _init_properties_bitUtils_kt__nfcg4k();
    return bufFloat64;
  }
  var bufFloat64;
  var bufFloat32;
  function get_bufInt32() {
    _init_properties_bitUtils_kt__nfcg4k();
    return bufInt32;
  }
  var bufInt32;
  function get_lowIndex() {
    _init_properties_bitUtils_kt__nfcg4k();
    return lowIndex;
  }
  var lowIndex;
  function get_highIndex() {
    _init_properties_bitUtils_kt__nfcg4k();
    return highIndex;
  }
  var highIndex;
  function getNumberHashCode(obj) {
    _init_properties_bitUtils_kt__nfcg4k();
    // Inline function 'kotlin.js.jsBitwiseOr' call
    // Inline function 'kotlin.js.unsafeCast' call
    // Inline function 'kotlin.js.asDynamic' call
    if ((obj | 0) === obj) {
      return numberToInt(obj);
    }
    get_bufFloat64()[0] = obj;
    return imul(get_bufInt32()[get_highIndex()], 31) + get_bufInt32()[get_lowIndex()] | 0;
  }
  var properties_initialized_bitUtils_kt_i2bo3e;
  function _init_properties_bitUtils_kt__nfcg4k() {
    if (!properties_initialized_bitUtils_kt_i2bo3e) {
      properties_initialized_bitUtils_kt_i2bo3e = true;
      buf = new ArrayBuffer(8);
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.asDynamic' call
      bufFloat64 = new Float64Array(get_buf());
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.asDynamic' call
      bufFloat32 = new Float32Array(get_buf());
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.asDynamic' call
      bufInt32 = new Int32Array(get_buf());
      // Inline function 'kotlin.run' call
      get_bufFloat64()[0] = -1.0;
      lowIndex = !(get_bufInt32()[0] === 0) ? 1 : 0;
      highIndex = 1 - get_lowIndex() | 0;
    }
  }
  function get_ZERO() {
    _init_properties_boxedLong_kt__v24qrw();
    return ZERO;
  }
  var ZERO;
  function get_ONE() {
    _init_properties_boxedLong_kt__v24qrw();
    return ONE;
  }
  var ONE;
  function get_NEG_ONE() {
    _init_properties_boxedLong_kt__v24qrw();
    return NEG_ONE;
  }
  var NEG_ONE;
  function get_MAX_VALUE() {
    _init_properties_boxedLong_kt__v24qrw();
    return MAX_VALUE;
  }
  var MAX_VALUE;
  function get_MIN_VALUE() {
    _init_properties_boxedLong_kt__v24qrw();
    return MIN_VALUE;
  }
  var MIN_VALUE;
  function get_TWO_PWR_24_() {
    _init_properties_boxedLong_kt__v24qrw();
    return TWO_PWR_24_;
  }
  var TWO_PWR_24_;
  var longArrayClass;
  function compare(_this__u8e3s4, other) {
    _init_properties_boxedLong_kt__v24qrw();
    if (equalsLong(_this__u8e3s4, other)) {
      return 0;
    }
    var thisNeg = isNegative(_this__u8e3s4);
    var otherNeg = isNegative(other);
    return thisNeg && !otherNeg ? -1 : !thisNeg && otherNeg ? 1 : isNegative(subtract(_this__u8e3s4, other)) ? -1 : 1;
  }
  function convertToInt(_this__u8e3s4) {
    _init_properties_boxedLong_kt__v24qrw();
    return _this__u8e3s4.low_1;
  }
  function toNumber(_this__u8e3s4) {
    _init_properties_boxedLong_kt__v24qrw();
    return _this__u8e3s4.high_1 * 4.294967296E9 + getLowBitsUnsigned(_this__u8e3s4);
  }
  function toStringImpl(_this__u8e3s4, radix) {
    _init_properties_boxedLong_kt__v24qrw();
    if (isZero(_this__u8e3s4)) {
      return '0';
    }
    if (isNegative(_this__u8e3s4)) {
      if (equalsLong(_this__u8e3s4, get_MIN_VALUE())) {
        var radixLong = fromInt(radix);
        var div = divide(_this__u8e3s4, radixLong);
        var rem = convertToInt(subtract(multiply(div, radixLong), _this__u8e3s4));
        var tmp = toStringImpl(div, radix);
        // Inline function 'kotlin.js.asDynamic' call
        // Inline function 'kotlin.js.unsafeCast' call
        return tmp + rem.toString(radix);
      } else {
        return '-' + toStringImpl(negate(_this__u8e3s4), radix);
      }
    }
    var digitsPerTime = radix === 2 ? 31 : radix <= 10 ? 9 : radix <= 21 ? 7 : radix <= 35 ? 6 : 5;
    var radixToPower = fromNumber(Math.pow(radix, digitsPerTime));
    var rem_0 = _this__u8e3s4;
    var result = '';
    while (true) {
      var remDiv = divide(rem_0, radixToPower);
      var intval = convertToInt(subtract(rem_0, multiply(remDiv, radixToPower)));
      // Inline function 'kotlin.js.asDynamic' call
      // Inline function 'kotlin.js.unsafeCast' call
      var digits = intval.toString(radix);
      rem_0 = remDiv;
      if (isZero(rem_0)) {
        return digits + result;
      } else {
        while (digits.length < digitsPerTime) {
          digits = '0' + digits;
        }
        result = digits + result;
      }
    }
  }
  function equalsLong(_this__u8e3s4, other) {
    _init_properties_boxedLong_kt__v24qrw();
    return _this__u8e3s4.high_1 === other.high_1 && _this__u8e3s4.low_1 === other.low_1;
  }
  function hashCode(l) {
    _init_properties_boxedLong_kt__v24qrw();
    return l.low_1 ^ l.high_1;
  }
  function fromInt(value) {
    _init_properties_boxedLong_kt__v24qrw();
    return new Long(value, value < 0 ? -1 : 0);
  }
  function isNegative(_this__u8e3s4) {
    _init_properties_boxedLong_kt__v24qrw();
    return _this__u8e3s4.high_1 < 0;
  }
  function subtract(_this__u8e3s4, other) {
    _init_properties_boxedLong_kt__v24qrw();
    return add(_this__u8e3s4, negate(other));
  }
  function getLowBitsUnsigned(_this__u8e3s4) {
    _init_properties_boxedLong_kt__v24qrw();
    return _this__u8e3s4.low_1 >= 0 ? _this__u8e3s4.low_1 : 4.294967296E9 + _this__u8e3s4.low_1;
  }
  function isZero(_this__u8e3s4) {
    _init_properties_boxedLong_kt__v24qrw();
    return _this__u8e3s4.high_1 === 0 && _this__u8e3s4.low_1 === 0;
  }
  function multiply(_this__u8e3s4, other) {
    _init_properties_boxedLong_kt__v24qrw();
    if (isZero(_this__u8e3s4)) {
      return get_ZERO();
    } else if (isZero(other)) {
      return get_ZERO();
    }
    if (equalsLong(_this__u8e3s4, get_MIN_VALUE())) {
      return isOdd(other) ? get_MIN_VALUE() : get_ZERO();
    } else if (equalsLong(other, get_MIN_VALUE())) {
      return isOdd(_this__u8e3s4) ? get_MIN_VALUE() : get_ZERO();
    }
    if (isNegative(_this__u8e3s4)) {
      var tmp;
      if (isNegative(other)) {
        tmp = multiply(negate(_this__u8e3s4), negate(other));
      } else {
        tmp = negate(multiply(negate(_this__u8e3s4), other));
      }
      return tmp;
    } else if (isNegative(other)) {
      return negate(multiply(_this__u8e3s4, negate(other)));
    }
    if (lessThan(_this__u8e3s4, get_TWO_PWR_24_()) && lessThan(other, get_TWO_PWR_24_())) {
      return fromNumber(toNumber(_this__u8e3s4) * toNumber(other));
    }
    var a48 = _this__u8e3s4.high_1 >>> 16 | 0;
    var a32 = _this__u8e3s4.high_1 & 65535;
    var a16 = _this__u8e3s4.low_1 >>> 16 | 0;
    var a00 = _this__u8e3s4.low_1 & 65535;
    var b48 = other.high_1 >>> 16 | 0;
    var b32 = other.high_1 & 65535;
    var b16 = other.low_1 >>> 16 | 0;
    var b00 = other.low_1 & 65535;
    var c48 = 0;
    var c32 = 0;
    var c16 = 0;
    var c00 = 0;
    c00 = c00 + imul(a00, b00) | 0;
    c16 = c16 + (c00 >>> 16 | 0) | 0;
    c00 = c00 & 65535;
    c16 = c16 + imul(a16, b00) | 0;
    c32 = c32 + (c16 >>> 16 | 0) | 0;
    c16 = c16 & 65535;
    c16 = c16 + imul(a00, b16) | 0;
    c32 = c32 + (c16 >>> 16 | 0) | 0;
    c16 = c16 & 65535;
    c32 = c32 + imul(a32, b00) | 0;
    c48 = c48 + (c32 >>> 16 | 0) | 0;
    c32 = c32 & 65535;
    c32 = c32 + imul(a16, b16) | 0;
    c48 = c48 + (c32 >>> 16 | 0) | 0;
    c32 = c32 & 65535;
    c32 = c32 + imul(a00, b32) | 0;
    c48 = c48 + (c32 >>> 16 | 0) | 0;
    c32 = c32 & 65535;
    c48 = c48 + (((imul(a48, b00) + imul(a32, b16) | 0) + imul(a16, b32) | 0) + imul(a00, b48) | 0) | 0;
    c48 = c48 & 65535;
    return new Long(c16 << 16 | c00, c48 << 16 | c32);
  }
  function negate(_this__u8e3s4) {
    _init_properties_boxedLong_kt__v24qrw();
    return add(invert(_this__u8e3s4), new Long(1, 0));
  }
  function fromNumber(value) {
    _init_properties_boxedLong_kt__v24qrw();
    if (isNaN_0(value)) {
      return get_ZERO();
    } else if (value <= -9.223372036854776E18) {
      return get_MIN_VALUE();
    } else if (value + 1 >= 9.223372036854776E18) {
      return get_MAX_VALUE();
    } else if (value < 0) {
      return negate(fromNumber(-value));
    } else {
      var twoPwr32 = 4.294967296E9;
      // Inline function 'kotlin.js.jsBitwiseOr' call
      var tmp = value % twoPwr32 | 0;
      // Inline function 'kotlin.js.jsBitwiseOr' call
      var tmp$ret$1 = value / twoPwr32 | 0;
      return new Long(tmp, tmp$ret$1);
    }
  }
  function add(_this__u8e3s4, other) {
    _init_properties_boxedLong_kt__v24qrw();
    var a48 = _this__u8e3s4.high_1 >>> 16 | 0;
    var a32 = _this__u8e3s4.high_1 & 65535;
    var a16 = _this__u8e3s4.low_1 >>> 16 | 0;
    var a00 = _this__u8e3s4.low_1 & 65535;
    var b48 = other.high_1 >>> 16 | 0;
    var b32 = other.high_1 & 65535;
    var b16 = other.low_1 >>> 16 | 0;
    var b00 = other.low_1 & 65535;
    var c48 = 0;
    var c32 = 0;
    var c16 = 0;
    var c00 = 0;
    c00 = c00 + (a00 + b00 | 0) | 0;
    c16 = c16 + (c00 >>> 16 | 0) | 0;
    c00 = c00 & 65535;
    c16 = c16 + (a16 + b16 | 0) | 0;
    c32 = c32 + (c16 >>> 16 | 0) | 0;
    c16 = c16 & 65535;
    c32 = c32 + (a32 + b32 | 0) | 0;
    c48 = c48 + (c32 >>> 16 | 0) | 0;
    c32 = c32 & 65535;
    c48 = c48 + (a48 + b48 | 0) | 0;
    c48 = c48 & 65535;
    return new Long(c16 << 16 | c00, c48 << 16 | c32);
  }
  function isOdd(_this__u8e3s4) {
    _init_properties_boxedLong_kt__v24qrw();
    return (_this__u8e3s4.low_1 & 1) === 1;
  }
  function lessThan(_this__u8e3s4, other) {
    _init_properties_boxedLong_kt__v24qrw();
    return compare(_this__u8e3s4, other) < 0;
  }
  function invert(_this__u8e3s4) {
    _init_properties_boxedLong_kt__v24qrw();
    return new Long(~_this__u8e3s4.low_1, ~_this__u8e3s4.high_1);
  }
  function divide(_this__u8e3s4, other) {
    _init_properties_boxedLong_kt__v24qrw();
    if (isZero(other)) {
      throw Exception_init_$Create$_0('division by zero');
    } else if (isZero(_this__u8e3s4)) {
      return get_ZERO();
    }
    if (equalsLong(_this__u8e3s4, get_MIN_VALUE())) {
      if (equalsLong(other, get_ONE()) || equalsLong(other, get_NEG_ONE())) {
        return get_MIN_VALUE();
      } else if (equalsLong(other, get_MIN_VALUE())) {
        return get_ONE();
      } else {
        var halfThis = shiftRight(_this__u8e3s4, 1);
        var approx = shiftLeft(divide(halfThis, other), 1);
        if (equalsLong(approx, get_ZERO())) {
          return isNegative(other) ? get_ONE() : get_NEG_ONE();
        } else {
          var rem = subtract(_this__u8e3s4, multiply(other, approx));
          return add(approx, divide(rem, other));
        }
      }
    } else if (equalsLong(other, get_MIN_VALUE())) {
      return get_ZERO();
    }
    if (isNegative(_this__u8e3s4)) {
      var tmp;
      if (isNegative(other)) {
        tmp = divide(negate(_this__u8e3s4), negate(other));
      } else {
        tmp = negate(divide(negate(_this__u8e3s4), other));
      }
      return tmp;
    } else if (isNegative(other)) {
      return negate(divide(_this__u8e3s4, negate(other)));
    }
    var res = get_ZERO();
    var rem_0 = _this__u8e3s4;
    while (greaterThanOrEqual(rem_0, other)) {
      var approxDouble = toNumber(rem_0) / toNumber(other);
      var approx2 = Math.max(1.0, Math.floor(approxDouble));
      var log2 = Math.ceil(Math.log(approx2) / Math.LN2);
      var delta = log2 <= 48 ? 1.0 : Math.pow(2.0, log2 - 48);
      var approxRes = fromNumber(approx2);
      var approxRem = multiply(approxRes, other);
      while (isNegative(approxRem) || greaterThan(approxRem, rem_0)) {
        approx2 = approx2 - delta;
        approxRes = fromNumber(approx2);
        approxRem = multiply(approxRes, other);
      }
      if (isZero(approxRes)) {
        approxRes = get_ONE();
      }
      res = add(res, approxRes);
      rem_0 = subtract(rem_0, approxRem);
    }
    return res;
  }
  function shiftRight(_this__u8e3s4, numBits) {
    _init_properties_boxedLong_kt__v24qrw();
    var numBits_0 = numBits & 63;
    if (numBits_0 === 0) {
      return _this__u8e3s4;
    } else {
      if (numBits_0 < 32) {
        return new Long(_this__u8e3s4.low_1 >>> numBits_0 | 0 | _this__u8e3s4.high_1 << (32 - numBits_0 | 0), _this__u8e3s4.high_1 >> numBits_0);
      } else {
        return new Long(_this__u8e3s4.high_1 >> (numBits_0 - 32 | 0), _this__u8e3s4.high_1 >= 0 ? 0 : -1);
      }
    }
  }
  function shiftLeft(_this__u8e3s4, numBits) {
    _init_properties_boxedLong_kt__v24qrw();
    var numBits_0 = numBits & 63;
    if (numBits_0 === 0) {
      return _this__u8e3s4;
    } else {
      if (numBits_0 < 32) {
        return new Long(_this__u8e3s4.low_1 << numBits_0, _this__u8e3s4.high_1 << numBits_0 | (_this__u8e3s4.low_1 >>> (32 - numBits_0 | 0) | 0));
      } else {
        return new Long(0, _this__u8e3s4.low_1 << (numBits_0 - 32 | 0));
      }
    }
  }
  function greaterThan(_this__u8e3s4, other) {
    _init_properties_boxedLong_kt__v24qrw();
    return compare(_this__u8e3s4, other) > 0;
  }
  function greaterThanOrEqual(_this__u8e3s4, other) {
    _init_properties_boxedLong_kt__v24qrw();
    return compare(_this__u8e3s4, other) >= 0;
  }
  function numberToLong(a) {
    _init_properties_boxedLong_kt__v24qrw();
    var tmp;
    if (a instanceof Long) {
      tmp = a;
    } else {
      tmp = fromNumber(a);
    }
    return tmp;
  }
  function isLongArray(a) {
    _init_properties_boxedLong_kt__v24qrw();
    return isJsArray(a) && a.$type$ === 'LongArray';
  }
  function longArrayClass$lambda(it) {
    _init_properties_boxedLong_kt__v24qrw();
    return !(it == null) ? isLongArray(it) : false;
  }
  var properties_initialized_boxedLong_kt_lfwt2;
  function _init_properties_boxedLong_kt__v24qrw() {
    if (!properties_initialized_boxedLong_kt_lfwt2) {
      properties_initialized_boxedLong_kt_lfwt2 = true;
      ZERO = fromInt(0);
      ONE = fromInt(1);
      NEG_ONE = fromInt(-1);
      MAX_VALUE = new Long(-1, 2147483647);
      MIN_VALUE = new Long(0, -2147483648);
      TWO_PWR_24_ = fromInt(16777216);
      // Inline function 'kotlin.js.unsafeCast' call
      var tmp = Array;
      longArrayClass = new PrimitiveKClassImpl(tmp, 'LongArray', longArrayClass$lambda);
    }
  }
  function isString(a) {
    return typeof a === 'string';
  }
  function charCodeAt(_this__u8e3s4, index) {
    // Inline function 'kotlin.js.asDynamic' call
    return _this__u8e3s4.charCodeAt(index);
  }
  function charSequenceLength(a) {
    var tmp;
    if (isString(a)) {
      // Inline function 'kotlin.js.asDynamic' call
      // Inline function 'kotlin.js.unsafeCast' call
      tmp = a.length;
    } else {
      tmp = a.get_length_g42xv3_k$();
    }
    return tmp;
  }
  function charSequenceSubSequence(a, startIndex, endIndex) {
    var tmp;
    if (isString(a)) {
      tmp = substring(a, startIndex, endIndex);
    } else {
      tmp = a.subSequence_hm5hnj_k$(startIndex, endIndex);
    }
    return tmp;
  }
  function arrayToString(array) {
    return joinToString_1(array, ', ', '[', ']', VOID, VOID, arrayToString$lambda);
  }
  function arrayToString$lambda(it) {
    return toString_1(it);
  }
  function compareTo(a, b) {
    var tmp;
    switch (typeof a) {
      case 'number':
        var tmp_0;
        if (typeof b === 'number') {
          tmp_0 = doubleCompareTo(a, b);
        } else {
          if (b instanceof Long) {
            tmp_0 = doubleCompareTo(a, toNumber(b));
          } else {
            tmp_0 = primitiveCompareTo(a, b);
          }
        }

        tmp = tmp_0;
        break;
      case 'string':
      case 'boolean':
      case 'bigint':
        tmp = primitiveCompareTo(a, b);
        break;
      default:
        tmp = compareToDoNotIntrinsicify(a, b);
        break;
    }
    return tmp;
  }
  function doubleCompareTo(a, b) {
    var tmp;
    if (a < b) {
      tmp = -1;
    } else if (a > b) {
      tmp = 1;
    } else if (a === b) {
      var tmp_0;
      if (a !== 0) {
        tmp_0 = 0;
      } else {
        // Inline function 'kotlin.js.asDynamic' call
        var ia = 1 / a;
        var tmp_1;
        // Inline function 'kotlin.js.asDynamic' call
        if (ia === 1 / b) {
          tmp_1 = 0;
        } else {
          if (ia < 0) {
            tmp_1 = -1;
          } else {
            tmp_1 = 1;
          }
        }
        tmp_0 = tmp_1;
      }
      tmp = tmp_0;
    } else if (a !== a) {
      tmp = b !== b ? 0 : 1;
    } else {
      tmp = -1;
    }
    return tmp;
  }
  function primitiveCompareTo(a, b) {
    return a < b ? -1 : a > b ? 1 : 0;
  }
  function compareToDoNotIntrinsicify(a, b) {
    return a.compareTo_hpufkf_k$(b);
  }
  function getObjectHashCode(obj) {
    // Inline function 'kotlin.js.jsIn' call
    if (!('kotlinHashCodeValue$' in obj)) {
      var hash = calculateRandomHash();
      var descriptor = new Object();
      descriptor.value = hash;
      descriptor.enumerable = false;
      Object.defineProperty(obj, 'kotlinHashCodeValue$', descriptor);
    }
    // Inline function 'kotlin.js.unsafeCast' call
    return obj['kotlinHashCodeValue$'];
  }
  function calculateRandomHash() {
    // Inline function 'kotlin.js.jsBitwiseOr' call
    return Math.random() * 4.294967296E9 | 0;
  }
  function objectCreate(proto) {
    proto = proto === VOID ? null : proto;
    return Object.create(proto);
  }
  function defineProp(obj, name, getter, setter, enumerable) {
    return Object.defineProperty(obj, name, {configurable: true, get: getter, set: setter, enumerable: enumerable});
  }
  function toString_1(o) {
    var tmp;
    if (o == null) {
      tmp = 'null';
    } else if (isArrayish(o)) {
      tmp = '[...]';
    } else if (!(typeof o.toString === 'function')) {
      tmp = anyToString(o);
    } else {
      // Inline function 'kotlin.js.unsafeCast' call
      tmp = o.toString();
    }
    return tmp;
  }
  function anyToString(o) {
    return Object.prototype.toString.call(o);
  }
  function hashCode_0(obj) {
    if (obj == null)
      return 0;
    var typeOf = typeof obj;
    var tmp;
    switch (typeOf) {
      case 'object':
        tmp = 'function' === typeof obj.hashCode ? obj.hashCode() : getObjectHashCode(obj);
        break;
      case 'function':
        tmp = getObjectHashCode(obj);
        break;
      case 'number':
        tmp = getNumberHashCode(obj);
        break;
      case 'boolean':
        // Inline function 'kotlin.js.unsafeCast' call

        tmp = getBooleanHashCode(obj);
        break;
      case 'string':
        tmp = getStringHashCode(String(obj));
        break;
      case 'bigint':
        // Inline function 'kotlin.js.unsafeCast' call

        tmp = getBigIntHashCode(obj);
        break;
      case 'symbol':
        tmp = getSymbolHashCode(obj);
        break;
      default:
        tmp = function () {
          throw new Error('Unexpected typeof `' + typeOf + '`');
        }();
        break;
    }
    return tmp;
  }
  function getBooleanHashCode(value) {
    return value ? 1231 : 1237;
  }
  function getStringHashCode(str) {
    var hash = 0;
    var length = str.length;
    var inductionVariable = 0;
    var last = length - 1 | 0;
    if (inductionVariable <= last)
      do {
        var i = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        // Inline function 'kotlin.js.asDynamic' call
        var code = str.charCodeAt(i);
        hash = imul(hash, 31) + code | 0;
      }
       while (!(i === last));
    return hash;
  }
  function getBigIntHashCode(value) {
    var shiftNumber = BigInt(32);
    var mask = BigInt(4.294967295E9);
    var bigNumber = abs(value);
    var hashCode = 0;
    var tmp;
    // Inline function 'kotlin.js.internal.isNegative' call
    if (value < 0) {
      tmp = -1;
    } else {
      tmp = 1;
    }
    var signum = tmp;
    $l$loop: while (true) {
      // Inline function 'kotlin.js.internal.isZero' call
      if (!!(bigNumber == 0)) {
        break $l$loop;
      }
      // Inline function 'kotlin.js.internal.and' call
      // Inline function 'kotlin.js.jsBitwiseAnd' call
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.asDynamic' call
      // Inline function 'kotlin.js.internal.toNumber' call
      var self_0 = bigNumber & mask;
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.asDynamic' call
      var chunk = Number(self_0);
      hashCode = imul(31, hashCode) + chunk | 0;
      // Inline function 'kotlin.js.internal.shr' call
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.asDynamic' call
      bigNumber = bigNumber >> shiftNumber;
    }
    return imul(hashCode, signum);
  }
  function getSymbolHashCode(value) {
    var hashCodeMap = symbolIsSharable(value) ? getSymbolMap() : getSymbolWeakMap();
    var cachedHashCode = hashCodeMap.get(value);
    if (cachedHashCode !== VOID)
      return cachedHashCode;
    var hash = calculateRandomHash();
    hashCodeMap.set(value, hash);
    return hash;
  }
  function symbolIsSharable(symbol) {
    return Symbol.keyFor(symbol) != VOID;
  }
  function getSymbolMap() {
    if (symbolMap === VOID) {
      symbolMap = new Map();
    }
    return symbolMap;
  }
  function getSymbolWeakMap() {
    if (symbolWeakMap === VOID) {
      symbolWeakMap = new WeakMap();
    }
    return symbolWeakMap;
  }
  var symbolMap;
  var symbolWeakMap;
  function equals(obj1, obj2) {
    if (obj1 == null) {
      return obj2 == null;
    }
    if (obj2 == null) {
      return false;
    }
    if (typeof obj1 === 'object' && typeof obj1.equals === 'function') {
      return obj1.equals(obj2);
    }
    if (obj1 !== obj1) {
      return obj2 !== obj2;
    }
    if (typeof obj1 === 'number' && typeof obj2 === 'number') {
      var tmp;
      if (obj1 === obj2) {
        var tmp_0;
        if (obj1 !== 0) {
          tmp_0 = true;
        } else {
          // Inline function 'kotlin.js.asDynamic' call
          var tmp_1 = 1 / obj1;
          // Inline function 'kotlin.js.asDynamic' call
          tmp_0 = tmp_1 === 1 / obj2;
        }
        tmp = tmp_0;
      } else {
        tmp = false;
      }
      return tmp;
    }
    return obj1 === obj2;
  }
  function unboxIntrinsic(x) {
    var message = 'Should be lowered';
    throw IllegalStateException_init_$Create$_0(toString_1(message));
  }
  function captureStack(instance, constructorFunction) {
    if (Error.captureStackTrace != null) {
      Error.captureStackTrace(instance, constructorFunction);
    } else {
      // Inline function 'kotlin.js.asDynamic' call
      instance.stack = (new Error()).stack;
    }
  }
  function protoOf(constructor) {
    return constructor.prototype;
  }
  function defineMessage(message, cause) {
    var tmp;
    if (isUndefined(message)) {
      var tmp_0;
      if (isUndefined(cause)) {
        tmp_0 = message;
      } else {
        var tmp1_elvis_lhs = cause == null ? null : cause.toString();
        tmp_0 = tmp1_elvis_lhs == null ? VOID : tmp1_elvis_lhs;
      }
      tmp = tmp_0;
    } else {
      tmp = message == null ? VOID : message;
    }
    return tmp;
  }
  function isUndefined(value) {
    return value === VOID;
  }
  function extendThrowable(this_, message, cause) {
    defineFieldOnInstance(this_, 'message', defineMessage(message, cause));
    defineFieldOnInstance(this_, 'cause', cause);
    defineFieldOnInstance(this_, 'name', Object.getPrototypeOf(this_).constructor.name);
  }
  function defineFieldOnInstance(this_, name, value) {
    Object.defineProperty(this_, name, {configurable: true, writable: true, value: value});
  }
  function ensureNotNull(v) {
    var tmp;
    if (v == null) {
      THROW_NPE();
    } else {
      tmp = v;
    }
    return tmp;
  }
  function THROW_NPE() {
    throw NullPointerException_init_$Create$();
  }
  function THROW_CCE() {
    throw ClassCastException_init_$Create$();
  }
  function createMetadata(kind, name, defaultConstructor, associatedObjectKey, associatedObjects, suspendArity) {
    var undef = VOID;
    var iid = kind === 'interface' ? generateInterfaceId() : VOID;
    return {kind: kind, simpleName: name, associatedObjectKey: associatedObjectKey, associatedObjects: associatedObjects, suspendArity: suspendArity, $kClass$: undef, defaultConstructor: defaultConstructor, iid: iid};
  }
  function generateInterfaceId() {
    if (globalInterfaceId === VOID) {
      globalInterfaceId = 0;
    }
    // Inline function 'kotlin.js.unsafeCast' call
    globalInterfaceId = globalInterfaceId + 1 | 0;
    // Inline function 'kotlin.js.unsafeCast' call
    return globalInterfaceId;
  }
  var globalInterfaceId;
  function initMetadataForClass(ctor, name, defaultConstructor, parent, interfaces, suspendArity, associatedObjectKey, associatedObjects) {
    var kind = 'class';
    initMetadataFor(kind, ctor, name, defaultConstructor, parent, interfaces, suspendArity, associatedObjectKey, associatedObjects);
  }
  function initMetadataFor(kind, ctor, name, defaultConstructor, parent, interfaces, suspendArity, associatedObjectKey, associatedObjects) {
    if (!(parent == null)) {
      ctor.prototype = Object.create(parent.prototype);
      ctor.prototype.constructor = ctor;
    }
    var metadata = createMetadata(kind, name, defaultConstructor, associatedObjectKey, associatedObjects, suspendArity);
    ctor.$metadata$ = metadata;
    if (!(interfaces == null)) {
      var receiver = !equals(metadata.iid, VOID) ? ctor : ctor.prototype;
      receiver.$imask$ = implement(interfaces);
    }
  }
  function initMetadataForObject(ctor, name, defaultConstructor, parent, interfaces, suspendArity, associatedObjectKey, associatedObjects) {
    var kind = 'object';
    initMetadataFor(kind, ctor, name, defaultConstructor, parent, interfaces, suspendArity, associatedObjectKey, associatedObjects);
  }
  function initMetadataForInterface(ctor, name, defaultConstructor, parent, interfaces, suspendArity, associatedObjectKey, associatedObjects) {
    var kind = 'interface';
    initMetadataFor(kind, ctor, name, defaultConstructor, parent, interfaces, suspendArity, associatedObjectKey, associatedObjects);
  }
  function initMetadataForLambda(ctor, parent, interfaces, suspendArity) {
    initMetadataForClass(ctor, 'Lambda', VOID, parent, interfaces, suspendArity, VOID, VOID);
  }
  function initMetadataForCoroutine(ctor, parent, interfaces, suspendArity) {
    initMetadataForClass(ctor, 'Coroutine', VOID, parent, interfaces, suspendArity, VOID, VOID);
  }
  function initMetadataForFunctionReference(ctor, parent, interfaces, suspendArity) {
    initMetadataForClass(ctor, 'FunctionReference', VOID, parent, interfaces, suspendArity, VOID, VOID);
  }
  function initMetadataForCompanion(ctor, parent, interfaces, suspendArity) {
    initMetadataForObject(ctor, 'Companion', VOID, parent, interfaces, suspendArity, VOID, VOID);
  }
  function numberToInt(a) {
    var tmp;
    if (a instanceof Long) {
      tmp = convertToInt(a);
    } else {
      tmp = doubleToInt(a);
    }
    return tmp;
  }
  function doubleToInt(a) {
    var tmp;
    if (a > 2147483647) {
      tmp = 2147483647;
    } else if (a < -2147483648) {
      tmp = -2147483648;
    } else {
      // Inline function 'kotlin.js.jsBitwiseOr' call
      tmp = a | 0;
    }
    return tmp;
  }
  function numberRangeToNumber(start, endInclusive) {
    return new IntRange(start, endInclusive);
  }
  function isArrayish(o) {
    return isJsArray(o) || isView(o);
  }
  function isJsArray(obj) {
    // Inline function 'kotlin.js.unsafeCast' call
    return Array.isArray(obj);
  }
  function isInterface(obj, iface) {
    return isInterfaceImpl(obj, iface.$metadata$.iid);
  }
  function isInterfaceImpl(obj, iface) {
    // Inline function 'kotlin.js.unsafeCast' call
    var tmp0_elvis_lhs = obj.$imask$;
    var tmp;
    if (tmp0_elvis_lhs == null) {
      return false;
    } else {
      tmp = tmp0_elvis_lhs;
    }
    var mask = tmp;
    return isBitSet(mask, iface);
  }
  function isArray(obj) {
    var tmp;
    if (isJsArray(obj)) {
      // Inline function 'kotlin.js.asDynamic' call
      tmp = !obj.$type$;
    } else {
      tmp = false;
    }
    return tmp;
  }
  function isNumber(a) {
    var tmp;
    if (typeof a === 'number') {
      tmp = true;
    } else {
      tmp = a instanceof Long;
    }
    return tmp;
  }
  function isComparable(value) {
    var type = typeof value;
    return type === 'string' || type === 'boolean' || isNumber(value) || isInterface(value, Comparable);
  }
  function isCharSequence(value) {
    return typeof value === 'string' || isInterface(value, CharSequence);
  }
  function isDoubleArray(a) {
    // Inline function 'kotlin.js.jsInstanceOf' call
    return a instanceof Float64Array;
  }
  function get_VOID() {
    _init_properties_void_kt__3zg9as();
    return VOID;
  }
  var VOID;
  var properties_initialized_void_kt_e4ret2;
  function _init_properties_void_kt__3zg9as() {
    if (!properties_initialized_void_kt_e4ret2) {
      properties_initialized_void_kt_e4ret2 = true;
      VOID = void 0;
    }
  }
  function copyOfRange(_this__u8e3s4, fromIndex, toIndex) {
    Companion_instance_2.checkRangeIndexes_mmy49x_k$(fromIndex, toIndex, _this__u8e3s4.length);
    // Inline function 'kotlin.js.asDynamic' call
    return _this__u8e3s4.slice(fromIndex, toIndex);
  }
  function asList(_this__u8e3s4) {
    // Inline function 'kotlin.js.unsafeCast' call
    // Inline function 'kotlin.js.asDynamic' call
    return new ArrayList(_this__u8e3s4);
  }
  function sortWith(_this__u8e3s4, comparator) {
    if (_this__u8e3s4.length > 1) {
      sortArrayWith(_this__u8e3s4, comparator);
    }
  }
  function copyOf(_this__u8e3s4, newSize) {
    // Inline function 'kotlin.require' call
    if (!(newSize >= 0)) {
      var message = 'Invalid new array size: ' + newSize + '.';
      throw IllegalArgumentException_init_$Create$_0(toString_1(message));
    }
    return fillFrom(_this__u8e3s4, new Int32Array(newSize));
  }
  function copyOf_0(_this__u8e3s4, newSize) {
    // Inline function 'kotlin.require' call
    if (!(newSize >= 0)) {
      var message = 'Invalid new array size: ' + newSize + '.';
      throw IllegalArgumentException_init_$Create$_0(toString_1(message));
    }
    return arrayCopyResize(_this__u8e3s4, newSize, null);
  }
  function Comparator() {
  }
  function isNaN_0(_this__u8e3s4) {
    return !(_this__u8e3s4 === _this__u8e3s4);
  }
  function isInfinite(_this__u8e3s4) {
    return _this__u8e3s4 === Infinity || _this__u8e3s4 === -Infinity;
  }
  function takeHighestOneBit(_this__u8e3s4) {
    var tmp;
    if (_this__u8e3s4 === 0) {
      tmp = 0;
    } else {
      // Inline function 'kotlin.countLeadingZeroBits' call
      tmp = 1 << (31 - clz32(_this__u8e3s4) | 0);
    }
    return tmp;
  }
  function Unit() {
  }
  protoOf(Unit).toString = function () {
    return 'kotlin.Unit';
  };
  var Unit_instance;
  function Unit_getInstance() {
    return Unit_instance;
  }
  function collectionToArray(collection) {
    return collectionToArrayCommonImpl(collection);
  }
  function mapCapacity(expectedSize) {
    return expectedSize;
  }
  function listOf(element) {
    // Inline function 'kotlin.arrayOf' call
    // Inline function 'kotlin.js.unsafeCast' call
    // Inline function 'kotlin.js.asDynamic' call
    var tmp$ret$2 = [element];
    return new ArrayList(tmp$ret$2);
  }
  function checkCountOverflow(count) {
    if (count < 0) {
      throwCountOverflow();
    }
    return count;
  }
  function checkIndexOverflow(index) {
    if (index < 0) {
      throwIndexOverflow();
    }
    return index;
  }
  function copyToArray(collection) {
    var tmp;
    // Inline function 'kotlin.js.asDynamic' call
    if (collection.toArray !== undefined) {
      // Inline function 'kotlin.js.asDynamic' call
      // Inline function 'kotlin.js.unsafeCast' call
      tmp = collection.toArray();
    } else {
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.asDynamic' call
      tmp = collectionToArray(collection);
    }
    return tmp;
  }
  function sortWith_0(_this__u8e3s4, comparator) {
    collectionsSort(_this__u8e3s4, comparator);
  }
  function collectionsSort(list, comparator) {
    if (list.get_size_woubt6_k$() <= 1)
      return Unit_instance;
    var array = copyToArray(list);
    sortArrayWith(array, comparator);
    var inductionVariable = 0;
    var last = array.length;
    if (inductionVariable < last)
      do {
        var i = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        list.set_82063s_k$(i, array[i]);
      }
       while (inductionVariable < last);
  }
  function AbstractMutableCollection() {
    AbstractCollection.call(this);
  }
  protoOf(AbstractMutableCollection).toJSON = function () {
    return this.toArray();
  };
  protoOf(AbstractMutableCollection).checkIsMutable_jn1ih0_k$ = function () {
  };
  function IteratorImpl($outer) {
    this.$this_1 = $outer;
    this.index_1 = 0;
    this.last_1 = -1;
  }
  protoOf(IteratorImpl).hasNext_bitz1p_k$ = function () {
    return this.index_1 < this.$this_1.get_size_woubt6_k$();
  };
  protoOf(IteratorImpl).next_20eer_k$ = function () {
    if (!this.hasNext_bitz1p_k$())
      throw NoSuchElementException_init_$Create$();
    var tmp = this;
    var _unary__edvuaz = this.index_1;
    this.index_1 = _unary__edvuaz + 1 | 0;
    tmp.last_1 = _unary__edvuaz;
    return this.$this_1.get_c1px32_k$(this.last_1);
  };
  function ListIteratorImpl($outer, index) {
    this.$this_2 = $outer;
    IteratorImpl.call(this, $outer);
    Companion_instance_2.checkPositionIndex_w4k0on_k$(index, this.$this_2.get_size_woubt6_k$());
    this.index_1 = index;
  }
  function AbstractMutableList() {
    AbstractMutableCollection.call(this);
    this.modCount_1 = 0;
  }
  protoOf(AbstractMutableList).add_utx5q5_k$ = function (element) {
    this.checkIsMutable_jn1ih0_k$();
    this.add_dl6gt3_k$(this.get_size_woubt6_k$(), element);
    return true;
  };
  protoOf(AbstractMutableList).iterator_jk1svi_k$ = function () {
    return new IteratorImpl(this);
  };
  protoOf(AbstractMutableList).contains_aljjnj_k$ = function (element) {
    return this.indexOf_si1fv9_k$(element) >= 0;
  };
  protoOf(AbstractMutableList).indexOf_si1fv9_k$ = function (element) {
    var tmp$ret$1;
    $l$block: {
      // Inline function 'kotlin.collections.indexOfFirst' call
      var index = 0;
      var _iterator__ex2g4s = this.iterator_jk1svi_k$();
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var item = _iterator__ex2g4s.next_20eer_k$();
        if (equals(item, element)) {
          tmp$ret$1 = index;
          break $l$block;
        }
        index = index + 1 | 0;
      }
      tmp$ret$1 = -1;
    }
    return tmp$ret$1;
  };
  protoOf(AbstractMutableList).listIterator_70e65o_k$ = function (index) {
    return new ListIteratorImpl(this, index);
  };
  protoOf(AbstractMutableList).equals = function (other) {
    if (other === this)
      return true;
    if (!(!(other == null) ? isInterface(other, KtList) : false))
      return false;
    return Companion_instance_2.orderedEquals_jt170c_k$(this, other);
  };
  protoOf(AbstractMutableList).hashCode = function () {
    return Companion_instance_2.orderedHashCode_srkix_k$(this);
  };
  function AbstractMutableMap() {
    AbstractMap.call(this);
    this.keysView_1 = null;
    this.valuesView_1 = null;
  }
  function AbstractMutableSet() {
    AbstractMutableCollection.call(this);
  }
  protoOf(AbstractMutableSet).equals = function (other) {
    if (other === this)
      return true;
    if (!(!(other == null) ? isInterface(other, KtSet) : false))
      return false;
    return Companion_instance_4.setEquals_mjzluv_k$(this, other);
  };
  protoOf(AbstractMutableSet).hashCode = function () {
    return Companion_instance_4.unorderedHashCode_8c2ypq_k$(this);
  };
  function arrayOfUninitializedElements(capacity) {
    // Inline function 'kotlin.require' call
    if (!(capacity >= 0)) {
      var message = 'capacity must be non-negative.';
      throw IllegalArgumentException_init_$Create$_0(toString_1(message));
    }
    // Inline function 'kotlin.arrayOfNulls' call
    // Inline function 'kotlin.js.unsafeCast' call
    // Inline function 'kotlin.js.asDynamic' call
    return Array(capacity);
  }
  function resetRange(_this__u8e3s4, fromIndex, toIndex) {
    // Inline function 'kotlin.js.nativeFill' call
    // Inline function 'kotlin.js.asDynamic' call
    _this__u8e3s4.fill(null, fromIndex, toIndex);
  }
  function copyOfUninitializedElements(_this__u8e3s4, newSize) {
    // Inline function 'kotlin.js.unsafeCast' call
    // Inline function 'kotlin.js.asDynamic' call
    return copyOf_0(_this__u8e3s4, newSize);
  }
  function Companion_0() {
    Companion_instance_0 = this;
    var tmp = this;
    // Inline function 'kotlin.also' call
    var this_0 = ArrayList_init_$Create$_0(0);
    this_0.isReadOnly_1 = true;
    tmp.Empty_1 = this_0;
  }
  var Companion_instance_0;
  function Companion_getInstance_0() {
    if (Companion_instance_0 == null)
      new Companion_0();
    return Companion_instance_0;
  }
  function ArrayList_init_$Init$($this) {
    // Inline function 'kotlin.emptyArray' call
    var tmp$ret$0 = [];
    ArrayList.call($this, tmp$ret$0);
    return $this;
  }
  function ArrayList_init_$Create$() {
    return ArrayList_init_$Init$(objectCreate(protoOf(ArrayList)));
  }
  function ArrayList_init_$Init$_0(initialCapacity, $this) {
    // Inline function 'kotlin.emptyArray' call
    var tmp$ret$0 = [];
    ArrayList.call($this, tmp$ret$0);
    // Inline function 'kotlin.require' call
    if (!(initialCapacity >= 0)) {
      var message = 'Negative initial capacity: ' + initialCapacity;
      throw IllegalArgumentException_init_$Create$_0(toString_1(message));
    }
    return $this;
  }
  function ArrayList_init_$Create$_0(initialCapacity) {
    return ArrayList_init_$Init$_0(initialCapacity, objectCreate(protoOf(ArrayList)));
  }
  function ArrayList_init_$Init$_1(elements, $this) {
    // Inline function 'kotlin.collections.toTypedArray' call
    var tmp$ret$0 = copyToArray(elements);
    ArrayList.call($this, tmp$ret$0);
    return $this;
  }
  function ArrayList_init_$Create$_1(elements) {
    return ArrayList_init_$Init$_1(elements, objectCreate(protoOf(ArrayList)));
  }
  function rangeCheck($this, index) {
    // Inline function 'kotlin.apply' call
    Companion_instance_2.checkElementIndex_s0yg86_k$(index, $this.get_size_woubt6_k$());
    return index;
  }
  function insertionRangeCheck($this, index) {
    // Inline function 'kotlin.apply' call
    Companion_instance_2.checkPositionIndex_w4k0on_k$(index, $this.get_size_woubt6_k$());
    return index;
  }
  function ArrayList(array) {
    Companion_getInstance_0();
    AbstractMutableList.call(this);
    this.array_1 = array;
    this.isReadOnly_1 = false;
  }
  protoOf(ArrayList).get_size_woubt6_k$ = function () {
    return this.array_1.length;
  };
  protoOf(ArrayList).get_c1px32_k$ = function (index) {
    var tmp = this.array_1[rangeCheck(this, index)];
    return (tmp == null ? true : !(tmp == null)) ? tmp : THROW_CCE();
  };
  protoOf(ArrayList).set_82063s_k$ = function (index, element) {
    this.checkIsMutable_jn1ih0_k$();
    rangeCheck(this, index);
    // Inline function 'kotlin.apply' call
    var this_0 = this.array_1[index];
    this.array_1[index] = element;
    var tmp = this_0;
    return (tmp == null ? true : !(tmp == null)) ? tmp : THROW_CCE();
  };
  protoOf(ArrayList).add_utx5q5_k$ = function (element) {
    this.checkIsMutable_jn1ih0_k$();
    // Inline function 'kotlin.js.asDynamic' call
    this.array_1.push(element);
    this.modCount_1 = this.modCount_1 + 1 | 0;
    return true;
  };
  protoOf(ArrayList).add_dl6gt3_k$ = function (index, element) {
    this.checkIsMutable_jn1ih0_k$();
    // Inline function 'kotlin.js.asDynamic' call
    this.array_1.splice(insertionRangeCheck(this, index), 0, element);
    this.modCount_1 = this.modCount_1 + 1 | 0;
  };
  protoOf(ArrayList).indexOf_si1fv9_k$ = function (element) {
    return indexOf_0(this.array_1, element);
  };
  protoOf(ArrayList).toString = function () {
    return arrayToString(this.array_1);
  };
  protoOf(ArrayList).toArray_jjyjqa_k$ = function () {
    return [].slice.call(this.array_1);
  };
  protoOf(ArrayList).toArray = function () {
    return this.toArray_jjyjqa_k$();
  };
  protoOf(ArrayList).checkIsMutable_jn1ih0_k$ = function () {
    if (this.isReadOnly_1)
      throw UnsupportedOperationException_init_$Create$();
  };
  var _stableSortingIsSupported;
  function sortArrayWith(array, comparator) {
    if (getStableSortingIsSupported()) {
      var comparison = sortArrayWith$lambda(comparator);
      // Inline function 'kotlin.js.asDynamic' call
      array.sort(comparison);
    } else {
      // Inline function 'kotlin.js.unsafeCast' call
      // Inline function 'kotlin.js.asDynamic' call
      mergeSort(array, 0, get_lastIndex_0(array), comparator);
    }
  }
  function getStableSortingIsSupported() {
    var tmp0_safe_receiver = _stableSortingIsSupported;
    if (tmp0_safe_receiver == null)
      null;
    else {
      // Inline function 'kotlin.let' call
      return tmp0_safe_receiver;
    }
    _stableSortingIsSupported = false;
    // Inline function 'kotlin.js.unsafeCast' call
    var array = [];
    var inductionVariable = 0;
    if (inductionVariable < 600)
      do {
        var index = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        // Inline function 'kotlin.js.asDynamic' call
        array.push(index);
      }
       while (inductionVariable < 600);
    var comparison = getStableSortingIsSupported$lambda;
    // Inline function 'kotlin.js.asDynamic' call
    array.sort(comparison);
    var inductionVariable_0 = 1;
    var last = array.length;
    if (inductionVariable_0 < last)
      do {
        var index_0 = inductionVariable_0;
        inductionVariable_0 = inductionVariable_0 + 1 | 0;
        var a = array[index_0 - 1 | 0];
        var b = array[index_0];
        if ((a & 3) === (b & 3) && a >= b)
          return false;
      }
       while (inductionVariable_0 < last);
    _stableSortingIsSupported = true;
    return true;
  }
  function mergeSort(array, start, endInclusive, comparator) {
    // Inline function 'kotlin.arrayOfNulls' call
    var size = array.length;
    // Inline function 'kotlin.js.unsafeCast' call
    // Inline function 'kotlin.js.asDynamic' call
    var buffer = Array(size);
    var result = mergeSort_0(array, buffer, start, endInclusive, comparator);
    if (!(result === array)) {
      var inductionVariable = start;
      if (inductionVariable <= endInclusive)
        do {
          var i = inductionVariable;
          inductionVariable = inductionVariable + 1 | 0;
          array[i] = result[i];
        }
         while (!(i === endInclusive));
    }
  }
  function mergeSort_0(array, buffer, start, end, comparator) {
    if (start === end) {
      return array;
    }
    var median = (start + end | 0) / 2 | 0;
    var left = mergeSort_0(array, buffer, start, median, comparator);
    var right = mergeSort_0(array, buffer, median + 1 | 0, end, comparator);
    var target = left === buffer ? array : buffer;
    var leftIndex = start;
    var rightIndex = median + 1 | 0;
    var inductionVariable = start;
    if (inductionVariable <= end)
      do {
        var i = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        if (leftIndex <= median && rightIndex <= end) {
          var leftValue = left[leftIndex];
          var rightValue = right[rightIndex];
          if (comparator.compare(leftValue, rightValue) <= 0) {
            target[i] = leftValue;
            leftIndex = leftIndex + 1 | 0;
          } else {
            target[i] = rightValue;
            rightIndex = rightIndex + 1 | 0;
          }
        } else if (leftIndex <= median) {
          target[i] = left[leftIndex];
          leftIndex = leftIndex + 1 | 0;
        } else {
          target[i] = right[rightIndex];
          rightIndex = rightIndex + 1 | 0;
        }
      }
       while (!(i === end));
    return target;
  }
  function sortArrayWith$lambda($comparator) {
    return function (a, b) {
      return $comparator.compare(a, b);
    };
  }
  function getStableSortingIsSupported$lambda(a, b) {
    return (a & 3) - (b & 3) | 0;
  }
  function HashMap_init_$Init$(internalMap, $this) {
    AbstractMutableMap.call($this);
    HashMap.call($this);
    $this.internalMap_1 = internalMap;
    return $this;
  }
  function HashMap_init_$Init$_0($this) {
    HashMap_init_$Init$(InternalHashMap_init_$Create$(), $this);
    return $this;
  }
  function HashMap_init_$Create$() {
    return HashMap_init_$Init$_0(objectCreate(protoOf(HashMap)));
  }
  function HashMap_init_$Init$_1(initialCapacity, loadFactor, $this) {
    HashMap_init_$Init$(InternalHashMap_init_$Create$_0(initialCapacity, loadFactor), $this);
    return $this;
  }
  function HashMap_init_$Init$_2(initialCapacity, $this) {
    HashMap_init_$Init$_1(initialCapacity, 1.0, $this);
    return $this;
  }
  protoOf(HashMap).containsKey_aw81wo_k$ = function (key) {
    return this.internalMap_1.contains_vbgn2f_k$(key);
  };
  protoOf(HashMap).get_entries_p20ztl_k$ = function () {
    var tmp0_elvis_lhs = this.entriesView_1;
    var tmp;
    if (tmp0_elvis_lhs == null) {
      // Inline function 'kotlin.also' call
      var this_0 = new HashMapEntrySet(this.internalMap_1);
      this.entriesView_1 = this_0;
      tmp = this_0;
    } else {
      tmp = tmp0_elvis_lhs;
    }
    return tmp;
  };
  protoOf(HashMap).get_wei43m_k$ = function (key) {
    return this.internalMap_1.get_wei43m_k$(key);
  };
  protoOf(HashMap).put_4fpzoq_k$ = function (key, value) {
    return this.internalMap_1.put_4fpzoq_k$(key, value);
  };
  protoOf(HashMap).get_size_woubt6_k$ = function () {
    return this.internalMap_1.get_size_woubt6_k$();
  };
  function HashMap() {
    this.entriesView_1 = null;
  }
  function HashMapEntrySet(backing) {
    HashMapEntrySetBase.call(this, backing);
  }
  protoOf(HashMapEntrySet).iterator_jk1svi_k$ = function () {
    return this.backing_1.entriesIterator_or017i_k$();
  };
  function HashMapEntrySetBase(backing) {
    AbstractMutableSet.call(this);
    this.backing_1 = backing;
  }
  protoOf(HashMapEntrySetBase).get_size_woubt6_k$ = function () {
    return this.backing_1.get_size_woubt6_k$();
  };
  protoOf(HashMapEntrySetBase).isEmpty_y1axqb_k$ = function () {
    return this.backing_1.get_size_woubt6_k$() === 0;
  };
  protoOf(HashMapEntrySetBase).contains_pftbw2_k$ = function (element) {
    return this.backing_1.containsEntry_jg6xfi_k$(element);
  };
  protoOf(HashMapEntrySetBase).contains_aljjnj_k$ = function (element) {
    if (!(!(element == null) ? isInterface(element, Entry) : false))
      return false;
    return this.contains_pftbw2_k$((!(element == null) ? isInterface(element, Entry) : false) ? element : THROW_CCE());
  };
  protoOf(HashMapEntrySetBase).add_k8z7xs_k$ = function (element) {
    throw UnsupportedOperationException_init_$Create$();
  };
  protoOf(HashMapEntrySetBase).add_utx5q5_k$ = function (element) {
    return this.add_k8z7xs_k$((!(element == null) ? isInterface(element, Entry) : false) ? element : THROW_CCE());
  };
  protoOf(HashMapEntrySetBase).containsAll_bwkf3g_k$ = function (elements) {
    return this.backing_1.containsAllEntries_m9iqdx_k$(elements);
  };
  function computeHashSize($this, capacity) {
    return takeHighestOneBit(imul(coerceAtLeast(capacity, 1), 3));
  }
  function computeShift($this, hashSize) {
    // Inline function 'kotlin.countLeadingZeroBits' call
    return clz32(hashSize) + 1 | 0;
  }
  function checkForComodification($this) {
    if (!($this.map_1.modCount_1 === $this.expectedModCount_1))
      throw ConcurrentModificationException_init_$Create$_0('The backing map has been modified after this entry was obtained.');
  }
  function InternalHashMap_init_$Init$($this) {
    InternalHashMap_init_$Init$_0(8, $this);
    return $this;
  }
  function InternalHashMap_init_$Create$() {
    return InternalHashMap_init_$Init$(objectCreate(protoOf(InternalHashMap)));
  }
  function InternalHashMap_init_$Init$_0(initialCapacity, $this) {
    InternalHashMap.call($this, arrayOfUninitializedElements(initialCapacity), null, new Int32Array(initialCapacity), new Int32Array(computeHashSize(Companion_instance_1, initialCapacity)), 2, 0);
    return $this;
  }
  function InternalHashMap_init_$Init$_1(initialCapacity, loadFactor, $this) {
    InternalHashMap_init_$Init$_0(initialCapacity, $this);
    // Inline function 'kotlin.require' call
    if (!(loadFactor > 0)) {
      var message = 'Non-positive load factor: ' + loadFactor;
      throw IllegalArgumentException_init_$Create$_0(toString_1(message));
    }
    return $this;
  }
  function InternalHashMap_init_$Create$_0(initialCapacity, loadFactor) {
    return InternalHashMap_init_$Init$_1(initialCapacity, loadFactor, objectCreate(protoOf(InternalHashMap)));
  }
  function _get_capacity__a9k9f3($this) {
    return $this.keysArray_1.length;
  }
  function _get_hashSize__tftcho($this) {
    return $this.hashArray_1.length;
  }
  function registerModification($this) {
    $this.modCount_1 = $this.modCount_1 + 1 | 0;
  }
  function ensureExtraCapacity($this, n) {
    if (shouldCompact($this, n)) {
      compact($this, true);
    } else {
      ensureCapacity($this, $this.length_1 + n | 0);
    }
  }
  function shouldCompact($this, extraCapacity) {
    var spareCapacity = _get_capacity__a9k9f3($this) - $this.length_1 | 0;
    var gaps = $this.length_1 - $this.get_size_woubt6_k$() | 0;
    return spareCapacity < extraCapacity && (gaps + spareCapacity | 0) >= extraCapacity && gaps >= (_get_capacity__a9k9f3($this) / 4 | 0);
  }
  function ensureCapacity($this, minCapacity) {
    if (minCapacity < 0)
      throw RuntimeException_init_$Create$_0('too many elements');
    if (minCapacity > _get_capacity__a9k9f3($this)) {
      var newSize = Companion_instance_2.newCapacity_k5ozfy_k$(_get_capacity__a9k9f3($this), minCapacity);
      $this.keysArray_1 = copyOfUninitializedElements($this.keysArray_1, newSize);
      var tmp = $this;
      var tmp0_safe_receiver = $this.valuesArray_1;
      tmp.valuesArray_1 = tmp0_safe_receiver == null ? null : copyOfUninitializedElements(tmp0_safe_receiver, newSize);
      $this.presenceArray_1 = copyOf($this.presenceArray_1, newSize);
      var newHashSize = computeHashSize(Companion_instance_1, newSize);
      if (newHashSize > _get_hashSize__tftcho($this)) {
        rehash($this, newHashSize);
      }
    }
  }
  function allocateValuesArray($this) {
    var curValuesArray = $this.valuesArray_1;
    if (!(curValuesArray == null))
      return curValuesArray;
    var newValuesArray = arrayOfUninitializedElements(_get_capacity__a9k9f3($this));
    $this.valuesArray_1 = newValuesArray;
    return newValuesArray;
  }
  function hash($this, key) {
    return key == null ? 0 : imul(hashCode_0(key), -1640531527) >>> $this.hashShift_1 | 0;
  }
  function compact($this, updateHashArray) {
    var i = 0;
    var j = 0;
    var valuesArray = $this.valuesArray_1;
    while (i < $this.length_1) {
      var hash = $this.presenceArray_1[i];
      if (hash >= 0) {
        $this.keysArray_1[j] = $this.keysArray_1[i];
        if (!(valuesArray == null)) {
          valuesArray[j] = valuesArray[i];
        }
        if (updateHashArray) {
          $this.presenceArray_1[j] = hash;
          $this.hashArray_1[hash] = j + 1 | 0;
        }
        j = j + 1 | 0;
      }
      i = i + 1 | 0;
    }
    resetRange($this.keysArray_1, j, $this.length_1);
    if (valuesArray == null)
      null;
    else {
      resetRange(valuesArray, j, $this.length_1);
    }
    $this.length_1 = j;
  }
  function rehash($this, newHashSize) {
    registerModification($this);
    if ($this.length_1 > $this._size_1) {
      compact($this, false);
    }
    $this.hashArray_1 = new Int32Array(newHashSize);
    $this.hashShift_1 = computeShift(Companion_instance_1, newHashSize);
    var i = 0;
    while (i < $this.length_1) {
      var _unary__edvuaz = i;
      i = _unary__edvuaz + 1 | 0;
      if (!putRehash($this, _unary__edvuaz)) {
        throw IllegalStateException_init_$Create$_0('This cannot happen with fixed magic multiplier and grow-only hash array. Have object hashCodes changed?');
      }
    }
  }
  function putRehash($this, i) {
    var hash_0 = hash($this, $this.keysArray_1[i]);
    var probesLeft = $this.maxProbeDistance_1;
    while (true) {
      var index = $this.hashArray_1[hash_0];
      if (index === 0) {
        $this.hashArray_1[hash_0] = i + 1 | 0;
        $this.presenceArray_1[i] = hash_0;
        return true;
      }
      probesLeft = probesLeft - 1 | 0;
      if (probesLeft < 0)
        return false;
      var _unary__edvuaz = hash_0;
      hash_0 = _unary__edvuaz - 1 | 0;
      if (_unary__edvuaz === 0)
        hash_0 = _get_hashSize__tftcho($this) - 1 | 0;
    }
  }
  function findKey($this, key) {
    var hash_0 = hash($this, key);
    var probesLeft = $this.maxProbeDistance_1;
    while (true) {
      var index = $this.hashArray_1[hash_0];
      if (index === 0)
        return -1;
      if (index > 0 && equals($this.keysArray_1[index - 1 | 0], key))
        return index - 1 | 0;
      probesLeft = probesLeft - 1 | 0;
      if (probesLeft < 0)
        return -1;
      var _unary__edvuaz = hash_0;
      hash_0 = _unary__edvuaz - 1 | 0;
      if (_unary__edvuaz === 0)
        hash_0 = _get_hashSize__tftcho($this) - 1 | 0;
    }
  }
  function addKey($this, key) {
    $this.checkIsMutable_h5js84_k$();
    retry: while (true) {
      var hash_0 = hash($this, key);
      var tentativeMaxProbeDistance = coerceAtMost(imul($this.maxProbeDistance_1, 2), _get_hashSize__tftcho($this) / 2 | 0);
      var probeDistance = 0;
      while (true) {
        var index = $this.hashArray_1[hash_0];
        if (index <= 0) {
          if ($this.length_1 >= _get_capacity__a9k9f3($this)) {
            ensureExtraCapacity($this, 1);
            continue retry;
          }
          var _unary__edvuaz = $this.length_1;
          $this.length_1 = _unary__edvuaz + 1 | 0;
          var putIndex = _unary__edvuaz;
          $this.keysArray_1[putIndex] = key;
          $this.presenceArray_1[putIndex] = hash_0;
          $this.hashArray_1[hash_0] = putIndex + 1 | 0;
          $this._size_1 = $this._size_1 + 1 | 0;
          registerModification($this);
          if (probeDistance > $this.maxProbeDistance_1)
            $this.maxProbeDistance_1 = probeDistance;
          return putIndex;
        }
        if (equals($this.keysArray_1[index - 1 | 0], key)) {
          return -index | 0;
        }
        probeDistance = probeDistance + 1 | 0;
        if (probeDistance > tentativeMaxProbeDistance) {
          rehash($this, imul(_get_hashSize__tftcho($this), 2));
          continue retry;
        }
        var _unary__edvuaz_0 = hash_0;
        hash_0 = _unary__edvuaz_0 - 1 | 0;
        if (_unary__edvuaz_0 === 0)
          hash_0 = _get_hashSize__tftcho($this) - 1 | 0;
      }
    }
  }
  function contentEquals($this, other) {
    return $this._size_1 === other.get_size_woubt6_k$() && $this.containsAllEntries_m9iqdx_k$(other.get_entries_p20ztl_k$());
  }
  function Companion_1() {
    this.MAGIC_1 = -1640531527;
    this.INITIAL_CAPACITY_1 = 8;
    this.INITIAL_MAX_PROBE_DISTANCE_1 = 2;
    this.TOMBSTONE_1 = -1;
  }
  var Companion_instance_1;
  function Companion_getInstance_1() {
    return Companion_instance_1;
  }
  function Itr(map) {
    this.map_1 = map;
    this.index_1 = 0;
    this.lastIndex_1 = -1;
    this.expectedModCount_1 = this.map_1.modCount_1;
    this.initNext_evzkid_k$();
  }
  protoOf(Itr).initNext_evzkid_k$ = function () {
    while (this.index_1 < this.map_1.length_1 && this.map_1.presenceArray_1[this.index_1] < 0) {
      this.index_1 = this.index_1 + 1 | 0;
    }
  };
  protoOf(Itr).hasNext_bitz1p_k$ = function () {
    return this.index_1 < this.map_1.length_1;
  };
  protoOf(Itr).checkForComodification_o4dljl_k$ = function () {
    if (!(this.map_1.modCount_1 === this.expectedModCount_1))
      throw ConcurrentModificationException_init_$Create$();
  };
  function EntriesItr(map) {
    Itr.call(this, map);
  }
  protoOf(EntriesItr).next_20eer_k$ = function () {
    this.checkForComodification_o4dljl_k$();
    if (this.index_1 >= this.map_1.length_1)
      throw NoSuchElementException_init_$Create$();
    var tmp = this;
    var _unary__edvuaz = this.index_1;
    this.index_1 = _unary__edvuaz + 1 | 0;
    tmp.lastIndex_1 = _unary__edvuaz;
    var result = new EntryRef(this.map_1, this.lastIndex_1);
    this.initNext_evzkid_k$();
    return result;
  };
  protoOf(EntriesItr).nextHashCode_b13whm_k$ = function () {
    if (this.index_1 >= this.map_1.length_1)
      throw NoSuchElementException_init_$Create$();
    var tmp = this;
    var _unary__edvuaz = this.index_1;
    this.index_1 = _unary__edvuaz + 1 | 0;
    tmp.lastIndex_1 = _unary__edvuaz;
    // Inline function 'kotlin.hashCode' call
    var tmp0_safe_receiver = this.map_1.keysArray_1[this.lastIndex_1];
    var tmp1_elvis_lhs = tmp0_safe_receiver == null ? null : hashCode_0(tmp0_safe_receiver);
    var tmp_0 = tmp1_elvis_lhs == null ? 0 : tmp1_elvis_lhs;
    // Inline function 'kotlin.hashCode' call
    var tmp0_safe_receiver_0 = ensureNotNull(this.map_1.valuesArray_1)[this.lastIndex_1];
    var tmp1_elvis_lhs_0 = tmp0_safe_receiver_0 == null ? null : hashCode_0(tmp0_safe_receiver_0);
    var result = tmp_0 ^ (tmp1_elvis_lhs_0 == null ? 0 : tmp1_elvis_lhs_0);
    this.initNext_evzkid_k$();
    return result;
  };
  protoOf(EntriesItr).nextAppendString_konuli_k$ = function (sb) {
    if (this.index_1 >= this.map_1.length_1)
      throw NoSuchElementException_init_$Create$();
    var tmp = this;
    var _unary__edvuaz = this.index_1;
    this.index_1 = _unary__edvuaz + 1 | 0;
    tmp.lastIndex_1 = _unary__edvuaz;
    var key = this.map_1.keysArray_1[this.lastIndex_1];
    if (equals(key, this.map_1))
      sb.append_22ad7x_k$('(this Map)');
    else
      sb.append_t8pm91_k$(key);
    sb.append_58al37_k$(_Char___init__impl__6a9atx(61));
    var value = ensureNotNull(this.map_1.valuesArray_1)[this.lastIndex_1];
    if (equals(value, this.map_1))
      sb.append_22ad7x_k$('(this Map)');
    else
      sb.append_t8pm91_k$(value);
    this.initNext_evzkid_k$();
  };
  function EntryRef(map, index) {
    this.map_1 = map;
    this.index_1 = index;
    this.expectedModCount_1 = this.map_1.modCount_1;
  }
  protoOf(EntryRef).get_key_18j28a_k$ = function () {
    checkForComodification(this);
    return this.map_1.keysArray_1[this.index_1];
  };
  protoOf(EntryRef).get_value_j01efc_k$ = function () {
    checkForComodification(this);
    return ensureNotNull(this.map_1.valuesArray_1)[this.index_1];
  };
  protoOf(EntryRef).equals = function (other) {
    var tmp;
    var tmp_0;
    if (!(other == null) ? isInterface(other, Entry) : false) {
      tmp_0 = equals(other.get_key_18j28a_k$(), this.get_key_18j28a_k$());
    } else {
      tmp_0 = false;
    }
    if (tmp_0) {
      tmp = equals(other.get_value_j01efc_k$(), this.get_value_j01efc_k$());
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(EntryRef).hashCode = function () {
    // Inline function 'kotlin.hashCode' call
    var tmp0_safe_receiver = this.get_key_18j28a_k$();
    var tmp1_elvis_lhs = tmp0_safe_receiver == null ? null : hashCode_0(tmp0_safe_receiver);
    var tmp = tmp1_elvis_lhs == null ? 0 : tmp1_elvis_lhs;
    // Inline function 'kotlin.hashCode' call
    var tmp0_safe_receiver_0 = this.get_value_j01efc_k$();
    var tmp1_elvis_lhs_0 = tmp0_safe_receiver_0 == null ? null : hashCode_0(tmp0_safe_receiver_0);
    return tmp ^ (tmp1_elvis_lhs_0 == null ? 0 : tmp1_elvis_lhs_0);
  };
  protoOf(EntryRef).toString = function () {
    return toString_0(this.get_key_18j28a_k$()) + '=' + toString_0(this.get_value_j01efc_k$());
  };
  function InternalHashMap(keysArray, valuesArray, presenceArray, hashArray, maxProbeDistance, length) {
    this.keysArray_1 = keysArray;
    this.valuesArray_1 = valuesArray;
    this.presenceArray_1 = presenceArray;
    this.hashArray_1 = hashArray;
    this.maxProbeDistance_1 = maxProbeDistance;
    this.length_1 = length;
    this.hashShift_1 = computeShift(Companion_instance_1, _get_hashSize__tftcho(this));
    this.modCount_1 = 0;
    this._size_1 = 0;
    this.isReadOnly_1 = false;
  }
  protoOf(InternalHashMap).get_size_woubt6_k$ = function () {
    return this._size_1;
  };
  protoOf(InternalHashMap).get_wei43m_k$ = function (key) {
    var index = findKey(this, key);
    if (index < 0)
      return null;
    return ensureNotNull(this.valuesArray_1)[index];
  };
  protoOf(InternalHashMap).contains_vbgn2f_k$ = function (key) {
    return findKey(this, key) >= 0;
  };
  protoOf(InternalHashMap).put_4fpzoq_k$ = function (key, value) {
    var index = addKey(this, key);
    var valuesArray = allocateValuesArray(this);
    if (index < 0) {
      var oldValue = valuesArray[(-index | 0) - 1 | 0];
      valuesArray[(-index | 0) - 1 | 0] = value;
      return oldValue;
    } else {
      valuesArray[index] = value;
      return null;
    }
  };
  protoOf(InternalHashMap).equals = function (other) {
    var tmp;
    if (other === this) {
      tmp = true;
    } else {
      var tmp_0;
      if (!(other == null) ? isInterface(other, KtMap) : false) {
        tmp_0 = contentEquals(this, other);
      } else {
        tmp_0 = false;
      }
      tmp = tmp_0;
    }
    return tmp;
  };
  protoOf(InternalHashMap).hashCode = function () {
    var result = 0;
    var it = this.entriesIterator_or017i_k$();
    while (it.hasNext_bitz1p_k$()) {
      result = result + it.nextHashCode_b13whm_k$() | 0;
    }
    return result;
  };
  protoOf(InternalHashMap).toString = function () {
    var sb = StringBuilder_init_$Create$(2 + imul(this._size_1, 3) | 0);
    sb.append_22ad7x_k$('{');
    var i = 0;
    var it = this.entriesIterator_or017i_k$();
    while (it.hasNext_bitz1p_k$()) {
      if (i > 0) {
        sb.append_22ad7x_k$(', ');
      }
      it.nextAppendString_konuli_k$(sb);
      i = i + 1 | 0;
    }
    sb.append_22ad7x_k$('}');
    return sb.toString();
  };
  protoOf(InternalHashMap).checkIsMutable_h5js84_k$ = function () {
    if (this.isReadOnly_1)
      throw UnsupportedOperationException_init_$Create$();
  };
  protoOf(InternalHashMap).containsEntry_jg6xfi_k$ = function (entry) {
    var index = findKey(this, entry.get_key_18j28a_k$());
    if (index < 0)
      return false;
    return equals(ensureNotNull(this.valuesArray_1)[index], entry.get_value_j01efc_k$());
  };
  protoOf(InternalHashMap).containsOtherEntry_yvdc55_k$ = function (entry) {
    return this.containsEntry_jg6xfi_k$(isInterface(entry, Entry) ? entry : THROW_CCE());
  };
  protoOf(InternalHashMap).entriesIterator_or017i_k$ = function () {
    return new EntriesItr(this);
  };
  function InternalMap() {
  }
  function LinkedHashMap_init_$Init$($this) {
    HashMap_init_$Init$_0($this);
    LinkedHashMap.call($this);
    return $this;
  }
  function LinkedHashMap_init_$Create$() {
    return LinkedHashMap_init_$Init$(objectCreate(protoOf(LinkedHashMap)));
  }
  function LinkedHashMap_init_$Init$_0(initialCapacity, $this) {
    HashMap_init_$Init$_2(initialCapacity, $this);
    LinkedHashMap.call($this);
    return $this;
  }
  function LinkedHashMap_init_$Create$_0(initialCapacity) {
    return LinkedHashMap_init_$Init$_0(initialCapacity, objectCreate(protoOf(LinkedHashMap)));
  }
  function LinkedHashMap() {
  }
  function RandomAccess() {
  }
  function UnsupportedOperationException_init_$Init$($this) {
    RuntimeException_init_$Init$($this);
    UnsupportedOperationException.call($this);
    return $this;
  }
  function UnsupportedOperationException_init_$Create$() {
    var tmp = UnsupportedOperationException_init_$Init$(objectCreate(protoOf(UnsupportedOperationException)));
    captureStack(tmp, UnsupportedOperationException_init_$Create$);
    return tmp;
  }
  function UnsupportedOperationException() {
    captureStack(this, UnsupportedOperationException);
  }
  function IllegalStateException_init_$Init$($this) {
    RuntimeException_init_$Init$($this);
    IllegalStateException.call($this);
    return $this;
  }
  function IllegalStateException_init_$Create$() {
    var tmp = IllegalStateException_init_$Init$(objectCreate(protoOf(IllegalStateException)));
    captureStack(tmp, IllegalStateException_init_$Create$);
    return tmp;
  }
  function IllegalStateException_init_$Init$_0(message, $this) {
    RuntimeException_init_$Init$_0(message, $this);
    IllegalStateException.call($this);
    return $this;
  }
  function IllegalStateException_init_$Create$_0(message) {
    var tmp = IllegalStateException_init_$Init$_0(message, objectCreate(protoOf(IllegalStateException)));
    captureStack(tmp, IllegalStateException_init_$Create$_0);
    return tmp;
  }
  function IllegalStateException() {
    captureStack(this, IllegalStateException);
  }
  function IllegalArgumentException_init_$Init$($this) {
    RuntimeException_init_$Init$($this);
    IllegalArgumentException.call($this);
    return $this;
  }
  function IllegalArgumentException_init_$Create$() {
    var tmp = IllegalArgumentException_init_$Init$(objectCreate(protoOf(IllegalArgumentException)));
    captureStack(tmp, IllegalArgumentException_init_$Create$);
    return tmp;
  }
  function IllegalArgumentException_init_$Init$_0(message, $this) {
    RuntimeException_init_$Init$_0(message, $this);
    IllegalArgumentException.call($this);
    return $this;
  }
  function IllegalArgumentException_init_$Create$_0(message) {
    var tmp = IllegalArgumentException_init_$Init$_0(message, objectCreate(protoOf(IllegalArgumentException)));
    captureStack(tmp, IllegalArgumentException_init_$Create$_0);
    return tmp;
  }
  function IllegalArgumentException() {
    captureStack(this, IllegalArgumentException);
  }
  function RuntimeException_init_$Init$($this) {
    Exception_init_$Init$($this);
    RuntimeException.call($this);
    return $this;
  }
  function RuntimeException_init_$Create$() {
    var tmp = RuntimeException_init_$Init$(objectCreate(protoOf(RuntimeException)));
    captureStack(tmp, RuntimeException_init_$Create$);
    return tmp;
  }
  function RuntimeException_init_$Init$_0(message, $this) {
    Exception_init_$Init$_0(message, $this);
    RuntimeException.call($this);
    return $this;
  }
  function RuntimeException_init_$Create$_0(message) {
    var tmp = RuntimeException_init_$Init$_0(message, objectCreate(protoOf(RuntimeException)));
    captureStack(tmp, RuntimeException_init_$Create$_0);
    return tmp;
  }
  function RuntimeException() {
    captureStack(this, RuntimeException);
  }
  function Exception_init_$Init$($this) {
    extendThrowable($this);
    Exception.call($this);
    return $this;
  }
  function Exception_init_$Create$() {
    var tmp = Exception_init_$Init$(objectCreate(protoOf(Exception)));
    captureStack(tmp, Exception_init_$Create$);
    return tmp;
  }
  function Exception_init_$Init$_0(message, $this) {
    extendThrowable($this, message);
    Exception.call($this);
    return $this;
  }
  function Exception_init_$Create$_0(message) {
    var tmp = Exception_init_$Init$_0(message, objectCreate(protoOf(Exception)));
    captureStack(tmp, Exception_init_$Create$_0);
    return tmp;
  }
  function Exception() {
    captureStack(this, Exception);
  }
  function NoSuchElementException_init_$Init$($this) {
    RuntimeException_init_$Init$($this);
    NoSuchElementException.call($this);
    return $this;
  }
  function NoSuchElementException_init_$Create$() {
    var tmp = NoSuchElementException_init_$Init$(objectCreate(protoOf(NoSuchElementException)));
    captureStack(tmp, NoSuchElementException_init_$Create$);
    return tmp;
  }
  function NoSuchElementException_init_$Init$_0(message, $this) {
    RuntimeException_init_$Init$_0(message, $this);
    NoSuchElementException.call($this);
    return $this;
  }
  function NoSuchElementException_init_$Create$_0(message) {
    var tmp = NoSuchElementException_init_$Init$_0(message, objectCreate(protoOf(NoSuchElementException)));
    captureStack(tmp, NoSuchElementException_init_$Create$_0);
    return tmp;
  }
  function NoSuchElementException() {
    captureStack(this, NoSuchElementException);
  }
  function IndexOutOfBoundsException_init_$Init$($this) {
    RuntimeException_init_$Init$($this);
    IndexOutOfBoundsException.call($this);
    return $this;
  }
  function IndexOutOfBoundsException_init_$Create$() {
    var tmp = IndexOutOfBoundsException_init_$Init$(objectCreate(protoOf(IndexOutOfBoundsException)));
    captureStack(tmp, IndexOutOfBoundsException_init_$Create$);
    return tmp;
  }
  function IndexOutOfBoundsException_init_$Init$_0(message, $this) {
    RuntimeException_init_$Init$_0(message, $this);
    IndexOutOfBoundsException.call($this);
    return $this;
  }
  function IndexOutOfBoundsException_init_$Create$_0(message) {
    var tmp = IndexOutOfBoundsException_init_$Init$_0(message, objectCreate(protoOf(IndexOutOfBoundsException)));
    captureStack(tmp, IndexOutOfBoundsException_init_$Create$_0);
    return tmp;
  }
  function IndexOutOfBoundsException() {
    captureStack(this, IndexOutOfBoundsException);
  }
  function ConcurrentModificationException_init_$Init$($this) {
    RuntimeException_init_$Init$($this);
    ConcurrentModificationException.call($this);
    return $this;
  }
  function ConcurrentModificationException_init_$Create$() {
    var tmp = ConcurrentModificationException_init_$Init$(objectCreate(protoOf(ConcurrentModificationException)));
    captureStack(tmp, ConcurrentModificationException_init_$Create$);
    return tmp;
  }
  function ConcurrentModificationException_init_$Init$_0(message, $this) {
    RuntimeException_init_$Init$_0(message, $this);
    ConcurrentModificationException.call($this);
    return $this;
  }
  function ConcurrentModificationException_init_$Create$_0(message) {
    var tmp = ConcurrentModificationException_init_$Init$_0(message, objectCreate(protoOf(ConcurrentModificationException)));
    captureStack(tmp, ConcurrentModificationException_init_$Create$_0);
    return tmp;
  }
  function ConcurrentModificationException() {
    captureStack(this, ConcurrentModificationException);
  }
  function ArithmeticException_init_$Init$($this) {
    RuntimeException_init_$Init$($this);
    ArithmeticException.call($this);
    return $this;
  }
  function ArithmeticException_init_$Create$() {
    var tmp = ArithmeticException_init_$Init$(objectCreate(protoOf(ArithmeticException)));
    captureStack(tmp, ArithmeticException_init_$Create$);
    return tmp;
  }
  function ArithmeticException_init_$Init$_0(message, $this) {
    RuntimeException_init_$Init$_0(message, $this);
    ArithmeticException.call($this);
    return $this;
  }
  function ArithmeticException_init_$Create$_0(message) {
    var tmp = ArithmeticException_init_$Init$_0(message, objectCreate(protoOf(ArithmeticException)));
    captureStack(tmp, ArithmeticException_init_$Create$_0);
    return tmp;
  }
  function ArithmeticException() {
    captureStack(this, ArithmeticException);
  }
  function NullPointerException_init_$Init$($this) {
    RuntimeException_init_$Init$($this);
    NullPointerException.call($this);
    return $this;
  }
  function NullPointerException_init_$Create$() {
    var tmp = NullPointerException_init_$Init$(objectCreate(protoOf(NullPointerException)));
    captureStack(tmp, NullPointerException_init_$Create$);
    return tmp;
  }
  function NullPointerException() {
    captureStack(this, NullPointerException);
  }
  function ClassCastException_init_$Init$($this) {
    RuntimeException_init_$Init$($this);
    ClassCastException.call($this);
    return $this;
  }
  function ClassCastException_init_$Create$() {
    var tmp = ClassCastException_init_$Init$(objectCreate(protoOf(ClassCastException)));
    captureStack(tmp, ClassCastException_init_$Create$);
    return tmp;
  }
  function ClassCastException() {
    captureStack(this, ClassCastException);
  }
  function fillFrom(src, dst) {
    var srcLen = src.length;
    var dstLen = dst.length;
    var index = 0;
    // Inline function 'kotlin.js.unsafeCast' call
    var arr = dst;
    while (index < srcLen && index < dstLen) {
      var tmp = index;
      var _unary__edvuaz = index;
      index = _unary__edvuaz + 1 | 0;
      arr[tmp] = src[_unary__edvuaz];
    }
    return dst;
  }
  function arrayCopyResize(source, newSize, defaultValue) {
    // Inline function 'kotlin.js.unsafeCast' call
    var result = source.slice(0, newSize);
    // Inline function 'kotlin.copyArrayType' call
    if (source.$type$ !== undefined) {
      result.$type$ = source.$type$;
    }
    var index = source.length;
    if (newSize > index) {
      // Inline function 'kotlin.js.asDynamic' call
      result.length = newSize;
      while (index < newSize) {
        var _unary__edvuaz = index;
        index = _unary__edvuaz + 1 | 0;
        result[_unary__edvuaz] = defaultValue;
      }
    }
    return result;
  }
  function round(x) {
    if (!(x % 0.5 === 0.0)) {
      return Math.round(x);
    }
    // Inline function 'kotlin.math.floor' call
    var floor = Math.floor(x);
    var tmp;
    if (floor % 2 === 0.0) {
      tmp = floor;
    } else {
      // Inline function 'kotlin.math.ceil' call
      tmp = Math.ceil(x);
    }
    return tmp;
  }
  function PrimitiveKClassImpl(jClass, givenSimpleName, isInstanceFunction) {
    KClassImpl.call(this);
    this.jClass_1 = jClass;
    this.givenSimpleName_1 = givenSimpleName;
    this.isInstanceFunction_1 = isInstanceFunction;
  }
  protoOf(PrimitiveKClassImpl).get_jClass_i6cf5d_k$ = function () {
    return this.jClass_1;
  };
  protoOf(PrimitiveKClassImpl).equals = function (other) {
    if (!(other instanceof PrimitiveKClassImpl))
      return false;
    return protoOf(KClassImpl).equals.call(this, other) && this.givenSimpleName_1 === other.givenSimpleName_1;
  };
  protoOf(PrimitiveKClassImpl).get_simpleName_r6f8py_k$ = function () {
    return this.givenSimpleName_1;
  };
  function KClassImpl() {
  }
  protoOf(KClassImpl).equals = function (other) {
    var tmp;
    if (other instanceof NothingKClassImpl) {
      tmp = false;
    } else {
      if (other instanceof KClassImpl) {
        tmp = equals(this.get_jClass_i6cf5d_k$(), other.get_jClass_i6cf5d_k$());
      } else {
        tmp = false;
      }
    }
    return tmp;
  };
  protoOf(KClassImpl).hashCode = function () {
    var tmp0_safe_receiver = this.get_simpleName_r6f8py_k$();
    var tmp1_elvis_lhs = tmp0_safe_receiver == null ? null : getStringHashCode(tmp0_safe_receiver);
    return tmp1_elvis_lhs == null ? 0 : tmp1_elvis_lhs;
  };
  protoOf(KClassImpl).toString = function () {
    return 'class ' + this.get_simpleName_r6f8py_k$();
  };
  function NothingKClassImpl() {
  }
  function StringBuilder_init_$Init$(capacity, $this) {
    StringBuilder_init_$Init$_0($this);
    return $this;
  }
  function StringBuilder_init_$Create$(capacity) {
    return StringBuilder_init_$Init$(capacity, objectCreate(protoOf(StringBuilder)));
  }
  function StringBuilder_init_$Init$_0($this) {
    StringBuilder.call($this, '');
    return $this;
  }
  function StringBuilder_init_$Create$_0() {
    return StringBuilder_init_$Init$_0(objectCreate(protoOf(StringBuilder)));
  }
  function StringBuilder(content) {
    this.string_1 = content;
  }
  protoOf(StringBuilder).get_length_g42xv3_k$ = function () {
    // Inline function 'kotlin.js.asDynamic' call
    return this.string_1.length;
  };
  protoOf(StringBuilder).subSequence_hm5hnj_k$ = function (startIndex, endIndex) {
    return substring(this.string_1, startIndex, endIndex);
  };
  protoOf(StringBuilder).append_58al37_k$ = function (value) {
    this.string_1 = this.string_1 + toString(value);
    return this;
  };
  protoOf(StringBuilder).append_jgojdo_k$ = function (value) {
    this.string_1 = this.string_1 + toString_0(value);
    return this;
  };
  protoOf(StringBuilder).append_t8pm91_k$ = function (value) {
    this.string_1 = this.string_1 + toString_0(value);
    return this;
  };
  protoOf(StringBuilder).append_22ad7x_k$ = function (value) {
    var tmp = this;
    var tmp_0 = this.string_1;
    tmp.string_1 = tmp_0 + (value == null ? 'null' : value);
    return this;
  };
  protoOf(StringBuilder).toString = function () {
    return this.string_1;
  };
  function uppercaseChar(_this__u8e3s4) {
    // Inline function 'kotlin.text.uppercase' call
    // Inline function 'kotlin.js.asDynamic' call
    // Inline function 'kotlin.js.unsafeCast' call
    var uppercase = toString(_this__u8e3s4).toUpperCase();
    return uppercase.length > 1 ? _this__u8e3s4 : charCodeAt(uppercase, 0);
  }
  function checkRadix(radix) {
    if (!(2 <= radix ? radix <= 36 : false)) {
      throw IllegalArgumentException_init_$Create$_0('radix ' + radix + ' was not in valid range 2..36');
    }
    return radix;
  }
  function toString_2(_this__u8e3s4, radix) {
    // Inline function 'kotlin.js.asDynamic' call
    return _this__u8e3s4.toString(checkRadix(radix));
  }
  var STRING_CASE_INSENSITIVE_ORDER;
  function substring(_this__u8e3s4, startIndex, endIndex) {
    _init_properties_stringJs_kt__bg7zye();
    // Inline function 'kotlin.js.asDynamic' call
    return _this__u8e3s4.substring(startIndex, endIndex);
  }
  function compareTo_0(_this__u8e3s4, other, ignoreCase) {
    ignoreCase = ignoreCase === VOID ? false : ignoreCase;
    _init_properties_stringJs_kt__bg7zye();
    if (ignoreCase) {
      var n1 = _this__u8e3s4.length;
      var n2 = other.length;
      // Inline function 'kotlin.comparisons.minOf' call
      var min = Math.min(n1, n2);
      if (min === 0)
        return n1 - n2 | 0;
      var inductionVariable = 0;
      if (inductionVariable < min)
        do {
          var index = inductionVariable;
          inductionVariable = inductionVariable + 1 | 0;
          var thisChar = charCodeAt(_this__u8e3s4, index);
          var otherChar = charCodeAt(other, index);
          if (!(thisChar === otherChar)) {
            thisChar = uppercaseChar(thisChar);
            otherChar = uppercaseChar(otherChar);
            if (!(thisChar === otherChar)) {
              // Inline function 'kotlin.text.lowercaseChar' call
              // Inline function 'kotlin.text.lowercase' call
              var this_0 = thisChar;
              // Inline function 'kotlin.js.asDynamic' call
              // Inline function 'kotlin.js.unsafeCast' call
              var tmp$ret$3 = toString(this_0).toLowerCase();
              thisChar = charCodeAt(tmp$ret$3, 0);
              // Inline function 'kotlin.text.lowercaseChar' call
              // Inline function 'kotlin.text.lowercase' call
              var this_1 = otherChar;
              // Inline function 'kotlin.js.asDynamic' call
              // Inline function 'kotlin.js.unsafeCast' call
              var tmp$ret$7 = toString(this_1).toLowerCase();
              otherChar = charCodeAt(tmp$ret$7, 0);
              if (!(thisChar === otherChar)) {
                return Char__compareTo_impl_ypi4mb(thisChar, otherChar);
              }
            }
          }
        }
         while (inductionVariable < min);
      return n1 - n2 | 0;
    } else {
      return compareTo(_this__u8e3s4, other);
    }
  }
  function sam$kotlin_Comparator$0(function_0) {
    this.function_1 = function_0;
  }
  protoOf(sam$kotlin_Comparator$0).compare_bczr_k$ = function (a, b) {
    return this.function_1(a, b);
  };
  protoOf(sam$kotlin_Comparator$0).compare = function (a, b) {
    return this.compare_bczr_k$(a, b);
  };
  protoOf(sam$kotlin_Comparator$0).getFunctionDelegate_jtodtf_k$ = function () {
    return this.function_1;
  };
  protoOf(sam$kotlin_Comparator$0).equals = function (other) {
    var tmp;
    if (!(other == null) ? isInterface(other, Comparator) : false) {
      var tmp_0;
      if (!(other == null) ? isInterface(other, FunctionAdapter) : false) {
        tmp_0 = equals(this.getFunctionDelegate_jtodtf_k$(), other.getFunctionDelegate_jtodtf_k$());
      } else {
        tmp_0 = false;
      }
      tmp = tmp_0;
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(sam$kotlin_Comparator$0).hashCode = function () {
    return hashCode_0(this.getFunctionDelegate_jtodtf_k$());
  };
  function STRING_CASE_INSENSITIVE_ORDER$lambda(a, b) {
    _init_properties_stringJs_kt__bg7zye();
    return compareTo_0(a, b, true);
  }
  var properties_initialized_stringJs_kt_nta8o4;
  function _init_properties_stringJs_kt__bg7zye() {
    if (!properties_initialized_stringJs_kt_nta8o4) {
      properties_initialized_stringJs_kt_nta8o4 = true;
      var tmp = STRING_CASE_INSENSITIVE_ORDER$lambda;
      STRING_CASE_INSENSITIVE_ORDER = new sam$kotlin_Comparator$0(tmp);
    }
  }
  function repeat(_this__u8e3s4, n) {
    // Inline function 'kotlin.require' call
    if (!(n >= 0)) {
      var message = "Count 'n' must be non-negative, but was " + n + '.';
      throw IllegalArgumentException_init_$Create$_0(toString_1(message));
    }
    var tmp;
    switch (n) {
      case 0:
        tmp = '';
        break;
      case 1:
        tmp = toString_1(_this__u8e3s4);
        break;
      default:
        var result = '';
        // Inline function 'kotlin.text.isEmpty' call

        if (!(charSequenceLength(_this__u8e3s4) === 0)) {
          var s = toString_1(_this__u8e3s4);
          var count = n;
          $l$loop: while (true) {
            if ((count & 1) === 1) {
              result = result + s;
            }
            count = count >>> 1 | 0;
            if (count === 0) {
              break $l$loop;
            }
            s = s + s;
          }
        }

        return result;
    }
    return tmp;
  }
  function AbstractCollection$toString$lambda(this$0) {
    return function (it) {
      return it === this$0 ? '(this Collection)' : toString_0(it);
    };
  }
  function AbstractCollection() {
  }
  protoOf(AbstractCollection).contains_aljjnj_k$ = function (element) {
    var tmp$ret$0;
    $l$block_0: {
      // Inline function 'kotlin.collections.any' call
      var tmp;
      if (isInterface(this, Collection)) {
        tmp = this.isEmpty_y1axqb_k$();
      } else {
        tmp = false;
      }
      if (tmp) {
        tmp$ret$0 = false;
        break $l$block_0;
      }
      var _iterator__ex2g4s = this.iterator_jk1svi_k$();
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var element_0 = _iterator__ex2g4s.next_20eer_k$();
        if (equals(element_0, element)) {
          tmp$ret$0 = true;
          break $l$block_0;
        }
      }
      tmp$ret$0 = false;
    }
    return tmp$ret$0;
  };
  protoOf(AbstractCollection).containsAll_bwkf3g_k$ = function (elements) {
    var tmp$ret$0;
    $l$block_0: {
      // Inline function 'kotlin.collections.all' call
      var tmp;
      if (isInterface(elements, Collection)) {
        tmp = elements.isEmpty_y1axqb_k$();
      } else {
        tmp = false;
      }
      if (tmp) {
        tmp$ret$0 = true;
        break $l$block_0;
      }
      var _iterator__ex2g4s = elements.iterator_jk1svi_k$();
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var element = _iterator__ex2g4s.next_20eer_k$();
        if (!this.contains_aljjnj_k$(element)) {
          tmp$ret$0 = false;
          break $l$block_0;
        }
      }
      tmp$ret$0 = true;
    }
    return tmp$ret$0;
  };
  protoOf(AbstractCollection).isEmpty_y1axqb_k$ = function () {
    return this.get_size_woubt6_k$() === 0;
  };
  protoOf(AbstractCollection).toString = function () {
    return joinToString_2(this, ', ', '[', ']', VOID, VOID, AbstractCollection$toString$lambda(this));
  };
  protoOf(AbstractCollection).toArray = function () {
    return collectionToArray(this);
  };
  function Companion_2() {
    this.maxArraySize_1 = 2147483639;
  }
  protoOf(Companion_2).checkElementIndex_s0yg86_k$ = function (index, size) {
    if (index < 0 || index >= size) {
      throw IndexOutOfBoundsException_init_$Create$_0('index: ' + index + ', size: ' + size);
    }
  };
  protoOf(Companion_2).checkPositionIndex_w4k0on_k$ = function (index, size) {
    if (index < 0 || index > size) {
      throw IndexOutOfBoundsException_init_$Create$_0('index: ' + index + ', size: ' + size);
    }
  };
  protoOf(Companion_2).checkRangeIndexes_mmy49x_k$ = function (fromIndex, toIndex, size) {
    if (fromIndex < 0 || toIndex > size) {
      throw IndexOutOfBoundsException_init_$Create$_0('fromIndex: ' + fromIndex + ', toIndex: ' + toIndex + ', size: ' + size);
    }
    if (fromIndex > toIndex) {
      throw IllegalArgumentException_init_$Create$_0('fromIndex: ' + fromIndex + ' > toIndex: ' + toIndex);
    }
  };
  protoOf(Companion_2).newCapacity_k5ozfy_k$ = function (oldCapacity, minCapacity) {
    var newCapacity = oldCapacity + (oldCapacity >> 1) | 0;
    if ((newCapacity - minCapacity | 0) < 0)
      newCapacity = minCapacity;
    if ((newCapacity - 2147483639 | 0) > 0)
      newCapacity = minCapacity > 2147483639 ? 2147483647 : 2147483639;
    return newCapacity;
  };
  protoOf(Companion_2).orderedHashCode_srkix_k$ = function (c) {
    var hashCode = 1;
    var _iterator__ex2g4s = c.iterator_jk1svi_k$();
    while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var e = _iterator__ex2g4s.next_20eer_k$();
      var tmp = imul(31, hashCode);
      var tmp1_elvis_lhs = e == null ? null : hashCode_0(e);
      hashCode = tmp + (tmp1_elvis_lhs == null ? 0 : tmp1_elvis_lhs) | 0;
    }
    return hashCode;
  };
  protoOf(Companion_2).orderedEquals_jt170c_k$ = function (c, other) {
    if (!(c.get_size_woubt6_k$() === other.get_size_woubt6_k$()))
      return false;
    var otherIterator = other.iterator_jk1svi_k$();
    var _iterator__ex2g4s = c.iterator_jk1svi_k$();
    while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var elem = _iterator__ex2g4s.next_20eer_k$();
      var elemOther = otherIterator.next_20eer_k$();
      if (!equals(elem, elemOther)) {
        return false;
      }
    }
    return true;
  };
  var Companion_instance_2;
  function Companion_getInstance_2() {
    return Companion_instance_2;
  }
  function toString_3($this, entry) {
    return toString_4($this, entry.get_key_18j28a_k$()) + '=' + toString_4($this, entry.get_value_j01efc_k$());
  }
  function toString_4($this, o) {
    return o === $this ? '(this Map)' : toString_0(o);
  }
  function implFindEntry($this, key) {
    var tmp0 = $this.get_entries_p20ztl_k$();
    var tmp$ret$1;
    $l$block: {
      // Inline function 'kotlin.collections.firstOrNull' call
      var _iterator__ex2g4s = tmp0.iterator_jk1svi_k$();
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var element = _iterator__ex2g4s.next_20eer_k$();
        if (equals(element.get_key_18j28a_k$(), key)) {
          tmp$ret$1 = element;
          break $l$block;
        }
      }
      tmp$ret$1 = null;
    }
    return tmp$ret$1;
  }
  function Companion_3() {
  }
  var Companion_instance_3;
  function Companion_getInstance_3() {
    return Companion_instance_3;
  }
  function AbstractMap$toString$lambda(this$0) {
    return function (it) {
      return toString_3(this$0, it);
    };
  }
  function AbstractMap() {
    this._keys_1 = null;
    this._values_1 = null;
  }
  protoOf(AbstractMap).containsKey_aw81wo_k$ = function (key) {
    return !(implFindEntry(this, key) == null);
  };
  protoOf(AbstractMap).containsEntry_50dpfo_k$ = function (entry) {
    if (!(!(entry == null) ? isInterface(entry, Entry) : false))
      return false;
    var key = entry.get_key_18j28a_k$();
    var value = entry.get_value_j01efc_k$();
    // Inline function 'kotlin.collections.get' call
    var ourValue = (isInterface(this, KtMap) ? this : THROW_CCE()).get_wei43m_k$(key);
    if (!equals(value, ourValue)) {
      return false;
    }
    var tmp;
    if (ourValue == null) {
      // Inline function 'kotlin.collections.containsKey' call
      tmp = !(isInterface(this, KtMap) ? this : THROW_CCE()).containsKey_aw81wo_k$(key);
    } else {
      tmp = false;
    }
    if (tmp) {
      return false;
    }
    return true;
  };
  protoOf(AbstractMap).equals = function (other) {
    if (other === this)
      return true;
    if (!(!(other == null) ? isInterface(other, KtMap) : false))
      return false;
    if (!(this.get_size_woubt6_k$() === other.get_size_woubt6_k$()))
      return false;
    var tmp0 = other.get_entries_p20ztl_k$();
    var tmp$ret$0;
    $l$block_0: {
      // Inline function 'kotlin.collections.all' call
      var tmp;
      if (isInterface(tmp0, Collection)) {
        tmp = tmp0.isEmpty_y1axqb_k$();
      } else {
        tmp = false;
      }
      if (tmp) {
        tmp$ret$0 = true;
        break $l$block_0;
      }
      var _iterator__ex2g4s = tmp0.iterator_jk1svi_k$();
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var element = _iterator__ex2g4s.next_20eer_k$();
        if (!this.containsEntry_50dpfo_k$(element)) {
          tmp$ret$0 = false;
          break $l$block_0;
        }
      }
      tmp$ret$0 = true;
    }
    return tmp$ret$0;
  };
  protoOf(AbstractMap).get_wei43m_k$ = function (key) {
    var tmp0_safe_receiver = implFindEntry(this, key);
    return tmp0_safe_receiver == null ? null : tmp0_safe_receiver.get_value_j01efc_k$();
  };
  protoOf(AbstractMap).hashCode = function () {
    return hashCode_0(this.get_entries_p20ztl_k$());
  };
  protoOf(AbstractMap).isEmpty_y1axqb_k$ = function () {
    return this.get_size_woubt6_k$() === 0;
  };
  protoOf(AbstractMap).get_size_woubt6_k$ = function () {
    return this.get_entries_p20ztl_k$().get_size_woubt6_k$();
  };
  protoOf(AbstractMap).toString = function () {
    var tmp = this.get_entries_p20ztl_k$();
    return joinToString_2(tmp, ', ', '{', '}', VOID, VOID, AbstractMap$toString$lambda(this));
  };
  function Companion_4() {
  }
  protoOf(Companion_4).unorderedHashCode_8c2ypq_k$ = function (c) {
    var hashCode = 0;
    var _iterator__ex2g4s = c.iterator_jk1svi_k$();
    while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var element = _iterator__ex2g4s.next_20eer_k$();
      var tmp = hashCode;
      var tmp1_elvis_lhs = element == null ? null : hashCode_0(element);
      hashCode = tmp + (tmp1_elvis_lhs == null ? 0 : tmp1_elvis_lhs) | 0;
    }
    return hashCode;
  };
  protoOf(Companion_4).setEquals_mjzluv_k$ = function (c, other) {
    if (!(c.get_size_woubt6_k$() === other.get_size_woubt6_k$()))
      return false;
    return c.containsAll_bwkf3g_k$(other);
  };
  var Companion_instance_4;
  function Companion_getInstance_4() {
    return Companion_instance_4;
  }
  function collectionToArrayCommonImpl(collection) {
    if (collection.isEmpty_y1axqb_k$()) {
      // Inline function 'kotlin.emptyArray' call
      return [];
    }
    // Inline function 'kotlin.arrayOfNulls' call
    var size = collection.get_size_woubt6_k$();
    var destination = Array(size);
    var iterator = collection.iterator_jk1svi_k$();
    var index = 0;
    while (iterator.hasNext_bitz1p_k$()) {
      var _unary__edvuaz = index;
      index = _unary__edvuaz + 1 | 0;
      destination[_unary__edvuaz] = iterator.next_20eer_k$();
    }
    return destination;
  }
  function listOf_0(elements) {
    return elements.length > 0 ? asList(elements) : emptyList();
  }
  function get_indices_0(_this__u8e3s4) {
    return numberRangeToNumber(0, _this__u8e3s4.get_size_woubt6_k$() - 1 | 0);
  }
  function EmptyList() {
    EmptyList_instance = this;
    this.serialVersionUID_1 = new Long(-1478467534, -1720727600);
  }
  protoOf(EmptyList).equals = function (other) {
    var tmp;
    if (!(other == null) ? isInterface(other, KtList) : false) {
      tmp = other.isEmpty_y1axqb_k$();
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(EmptyList).hashCode = function () {
    return 1;
  };
  protoOf(EmptyList).toString = function () {
    return '[]';
  };
  protoOf(EmptyList).get_size_woubt6_k$ = function () {
    return 0;
  };
  protoOf(EmptyList).isEmpty_y1axqb_k$ = function () {
    return true;
  };
  protoOf(EmptyList).get_c1px32_k$ = function (index) {
    throw IndexOutOfBoundsException_init_$Create$_0("Empty list doesn't contain element at index " + index + '.');
  };
  protoOf(EmptyList).iterator_jk1svi_k$ = function () {
    return EmptyIterator_instance;
  };
  protoOf(EmptyList).listIterator_70e65o_k$ = function (index) {
    if (!(index === 0))
      throw IndexOutOfBoundsException_init_$Create$_0('Index: ' + index);
    return EmptyIterator_instance;
  };
  var EmptyList_instance;
  function EmptyList_getInstance() {
    if (EmptyList_instance == null)
      new EmptyList();
    return EmptyList_instance;
  }
  function emptyList() {
    return EmptyList_getInstance();
  }
  function optimizeReadOnlyList(_this__u8e3s4) {
    switch (_this__u8e3s4.get_size_woubt6_k$()) {
      case 0:
        return emptyList();
      case 1:
        return listOf(_this__u8e3s4.get_c1px32_k$(0));
      default:
        return _this__u8e3s4;
    }
  }
  function get_lastIndex_1(_this__u8e3s4) {
    return _this__u8e3s4.get_size_woubt6_k$() - 1 | 0;
  }
  function EmptyIterator() {
  }
  protoOf(EmptyIterator).hasNext_bitz1p_k$ = function () {
    return false;
  };
  protoOf(EmptyIterator).next_20eer_k$ = function () {
    throw NoSuchElementException_init_$Create$();
  };
  var EmptyIterator_instance;
  function EmptyIterator_getInstance() {
    return EmptyIterator_instance;
  }
  function throwCountOverflow() {
    throw ArithmeticException_init_$Create$_0('Count overflow has happened.');
  }
  function throwIndexOverflow() {
    throw ArithmeticException_init_$Create$_0('Index overflow has happened.');
  }
  function collectionSizeOrDefault(_this__u8e3s4, default_0) {
    var tmp;
    if (isInterface(_this__u8e3s4, Collection)) {
      tmp = _this__u8e3s4.get_size_woubt6_k$();
    } else {
      tmp = default_0;
    }
    return tmp;
  }
  function mapOf(pairs) {
    return pairs.length > 0 ? toMap(pairs, LinkedHashMap_init_$Create$_0(mapCapacity(pairs.length))) : emptyMap();
  }
  function toMap(_this__u8e3s4, destination) {
    // Inline function 'kotlin.apply' call
    putAll(destination, _this__u8e3s4);
    return destination;
  }
  function emptyMap() {
    var tmp = EmptyMap_getInstance();
    return isInterface(tmp, KtMap) ? tmp : THROW_CCE();
  }
  function putAll(_this__u8e3s4, pairs) {
    var inductionVariable = 0;
    var last = pairs.length;
    while (inductionVariable < last) {
      var _destruct__k2r9zo = pairs[inductionVariable];
      inductionVariable = inductionVariable + 1 | 0;
      var key = _destruct__k2r9zo.component1_7eebsc_k$();
      var value = _destruct__k2r9zo.component2_7eebsb_k$();
      _this__u8e3s4.put_4fpzoq_k$(key, value);
    }
  }
  function EmptyMap() {
    EmptyMap_instance = this;
    this.serialVersionUID_1 = new Long(-888910638, 1920087921);
  }
  protoOf(EmptyMap).equals = function (other) {
    var tmp;
    if (!(other == null) ? isInterface(other, KtMap) : false) {
      tmp = other.isEmpty_y1axqb_k$();
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(EmptyMap).hashCode = function () {
    return 0;
  };
  protoOf(EmptyMap).toString = function () {
    return '{}';
  };
  protoOf(EmptyMap).get_size_woubt6_k$ = function () {
    return 0;
  };
  protoOf(EmptyMap).isEmpty_y1axqb_k$ = function () {
    return true;
  };
  protoOf(EmptyMap).containsKey_v2r3nj_k$ = function (key) {
    return false;
  };
  protoOf(EmptyMap).containsKey_aw81wo_k$ = function (key) {
    if (!(key == null ? true : !(key == null)))
      return false;
    return this.containsKey_v2r3nj_k$((key == null ? true : !(key == null)) ? key : THROW_CCE());
  };
  protoOf(EmptyMap).get_eccq09_k$ = function (key) {
    return null;
  };
  protoOf(EmptyMap).get_wei43m_k$ = function (key) {
    if (!(key == null ? true : !(key == null)))
      return null;
    return this.get_eccq09_k$((key == null ? true : !(key == null)) ? key : THROW_CCE());
  };
  protoOf(EmptyMap).get_entries_p20ztl_k$ = function () {
    return EmptySet_getInstance();
  };
  var EmptyMap_instance;
  function EmptyMap_getInstance() {
    if (EmptyMap_instance == null)
      new EmptyMap();
    return EmptyMap_instance;
  }
  function IntIterator() {
  }
  protoOf(IntIterator).next_20eer_k$ = function () {
    return this.nextInt_ujorgc_k$();
  };
  function EmptySet() {
    EmptySet_instance = this;
    this.serialVersionUID_1 = new Long(1993859828, 793161749);
  }
  protoOf(EmptySet).equals = function (other) {
    var tmp;
    if (!(other == null) ? isInterface(other, KtSet) : false) {
      tmp = other.isEmpty_y1axqb_k$();
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(EmptySet).hashCode = function () {
    return 0;
  };
  protoOf(EmptySet).toString = function () {
    return '[]';
  };
  protoOf(EmptySet).get_size_woubt6_k$ = function () {
    return 0;
  };
  protoOf(EmptySet).isEmpty_y1axqb_k$ = function () {
    return true;
  };
  protoOf(EmptySet).containsAll_4yme17_k$ = function (elements) {
    return elements.isEmpty_y1axqb_k$();
  };
  protoOf(EmptySet).containsAll_bwkf3g_k$ = function (elements) {
    return this.containsAll_4yme17_k$(elements);
  };
  protoOf(EmptySet).iterator_jk1svi_k$ = function () {
    return EmptyIterator_instance;
  };
  var EmptySet_instance;
  function EmptySet_getInstance() {
    if (EmptySet_instance == null)
      new EmptySet();
    return EmptySet_instance;
  }
  function compareValues(a, b) {
    if (a === b)
      return 0;
    if (a == null)
      return -1;
    if (b == null)
      return 1;
    return compareTo((!(a == null) ? isComparable(a) : false) ? a : THROW_CCE(), b);
  }
  function getProgressionLastElement(start, end, step) {
    var tmp;
    if (step > 0) {
      tmp = start >= end ? end : end - differenceModulo(end, start, step) | 0;
    } else if (step < 0) {
      tmp = start <= end ? end : end + differenceModulo(start, end, -step | 0) | 0;
    } else {
      throw IllegalArgumentException_init_$Create$_0('Step is zero.');
    }
    return tmp;
  }
  function differenceModulo(a, b, c) {
    return mod(mod(a, c) - mod(b, c) | 0, c);
  }
  function mod(a, b) {
    var mod = a % b | 0;
    return mod >= 0 ? mod : mod + b | 0;
  }
  function Companion_5() {
    Companion_instance_5 = this;
    this.EMPTY_1 = new IntRange(1, 0);
  }
  var Companion_instance_5;
  function Companion_getInstance_5() {
    if (Companion_instance_5 == null)
      new Companion_5();
    return Companion_instance_5;
  }
  function IntRange(start, endInclusive) {
    Companion_getInstance_5();
    IntProgression.call(this, start, endInclusive, 1);
  }
  protoOf(IntRange).get_start_iypx6h_k$ = function () {
    return this.first_1;
  };
  protoOf(IntRange).get_endInclusive_r07xpi_k$ = function () {
    return this.last_1;
  };
  protoOf(IntRange).isEmpty_y1axqb_k$ = function () {
    return this.first_1 > this.last_1;
  };
  protoOf(IntRange).equals = function (other) {
    var tmp;
    if (other instanceof IntRange) {
      tmp = this.isEmpty_y1axqb_k$() && other.isEmpty_y1axqb_k$() || (this.first_1 === other.first_1 && this.last_1 === other.last_1);
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(IntRange).hashCode = function () {
    return this.isEmpty_y1axqb_k$() ? -1 : imul(31, this.first_1) + this.last_1 | 0;
  };
  protoOf(IntRange).toString = function () {
    return '' + this.first_1 + '..' + this.last_1;
  };
  function IntProgressionIterator(first, last, step) {
    IntIterator.call(this);
    this.step_1 = step;
    this.finalElement_1 = last;
    this.hasNext_1 = this.step_1 > 0 ? first <= last : first >= last;
    this.next_1 = this.hasNext_1 ? first : this.finalElement_1;
  }
  protoOf(IntProgressionIterator).hasNext_bitz1p_k$ = function () {
    return this.hasNext_1;
  };
  protoOf(IntProgressionIterator).nextInt_ujorgc_k$ = function () {
    var value = this.next_1;
    if (value === this.finalElement_1) {
      if (!this.hasNext_1)
        throw NoSuchElementException_init_$Create$();
      this.hasNext_1 = false;
    } else {
      this.next_1 = this.next_1 + this.step_1 | 0;
    }
    return value;
  };
  function Companion_6() {
  }
  var Companion_instance_6;
  function Companion_getInstance_6() {
    return Companion_instance_6;
  }
  function IntProgression(start, endInclusive, step) {
    if (step === 0)
      throw IllegalArgumentException_init_$Create$_0('Step must be non-zero.');
    if (step === -2147483648)
      throw IllegalArgumentException_init_$Create$_0('Step must be greater than Int.MIN_VALUE to avoid overflow on negation.');
    this.first_1 = start;
    this.last_1 = getProgressionLastElement(start, endInclusive, step);
    this.step_1 = step;
  }
  protoOf(IntProgression).iterator_jk1svi_k$ = function () {
    return new IntProgressionIterator(this.first_1, this.last_1, this.step_1);
  };
  protoOf(IntProgression).isEmpty_y1axqb_k$ = function () {
    return this.step_1 > 0 ? this.first_1 > this.last_1 : this.first_1 < this.last_1;
  };
  protoOf(IntProgression).equals = function (other) {
    var tmp;
    if (other instanceof IntProgression) {
      tmp = this.isEmpty_y1axqb_k$() && other.isEmpty_y1axqb_k$() || (this.first_1 === other.first_1 && this.last_1 === other.last_1 && this.step_1 === other.step_1);
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(IntProgression).hashCode = function () {
    return this.isEmpty_y1axqb_k$() ? -1 : imul(31, imul(31, this.first_1) + this.last_1 | 0) + this.step_1 | 0;
  };
  protoOf(IntProgression).toString = function () {
    return this.step_1 > 0 ? '' + this.first_1 + '..' + this.last_1 + ' step ' + this.step_1 : '' + this.first_1 + ' downTo ' + this.last_1 + ' step ' + (-this.step_1 | 0);
  };
  function rangeTo(_this__u8e3s4, that) {
    return new ClosedDoubleRange(_this__u8e3s4, that);
  }
  function ClosedDoubleRange(start, endInclusive) {
    this._start_1 = start;
    this._endInclusive_1 = endInclusive;
  }
  protoOf(ClosedDoubleRange).get_start_iypx6h_k$ = function () {
    return this._start_1;
  };
  protoOf(ClosedDoubleRange).get_endInclusive_r07xpi_k$ = function () {
    return this._endInclusive_1;
  };
  protoOf(ClosedDoubleRange).isEmpty_y1axqb_k$ = function () {
    return !(this._start_1 <= this._endInclusive_1);
  };
  protoOf(ClosedDoubleRange).equals = function (other) {
    var tmp;
    if (other instanceof ClosedDoubleRange) {
      tmp = this.isEmpty_y1axqb_k$() && other.isEmpty_y1axqb_k$() || (this._start_1 === other._start_1 && this._endInclusive_1 === other._endInclusive_1);
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(ClosedDoubleRange).hashCode = function () {
    return this.isEmpty_y1axqb_k$() ? -1 : imul(31, getNumberHashCode(this._start_1)) + getNumberHashCode(this._endInclusive_1) | 0;
  };
  protoOf(ClosedDoubleRange).toString = function () {
    return '' + this._start_1 + '..' + this._endInclusive_1;
  };
  function appendElement(_this__u8e3s4, element, transform) {
    if (!(transform == null))
      _this__u8e3s4.append_jgojdo_k$(transform(element));
    else {
      if (element == null ? true : isCharSequence(element))
        _this__u8e3s4.append_jgojdo_k$(element);
      else {
        if (element instanceof Char)
          _this__u8e3s4.append_58al37_k$(element.value_1);
        else {
          _this__u8e3s4.append_jgojdo_k$(toString_1(element));
        }
      }
    }
  }
  function padStart(_this__u8e3s4, length, padChar) {
    padChar = padChar === VOID ? _Char___init__impl__6a9atx(32) : padChar;
    return toString_1(padStart_0(isCharSequence(_this__u8e3s4) ? _this__u8e3s4 : THROW_CCE(), length, padChar));
  }
  function padStart_0(_this__u8e3s4, length, padChar) {
    padChar = padChar === VOID ? _Char___init__impl__6a9atx(32) : padChar;
    if (length < 0)
      throw IllegalArgumentException_init_$Create$_0('Desired length ' + length + ' is less than zero.');
    if (length <= charSequenceLength(_this__u8e3s4))
      return charSequenceSubSequence(_this__u8e3s4, 0, charSequenceLength(_this__u8e3s4));
    var sb = StringBuilder_init_$Create$(length);
    var inductionVariable = 1;
    var last = length - charSequenceLength(_this__u8e3s4) | 0;
    if (inductionVariable <= last)
      do {
        var i = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        sb.append_58al37_k$(padChar);
      }
       while (!(i === last));
    sb.append_jgojdo_k$(_this__u8e3s4);
    return sb;
  }
  function Pair(first, second) {
    this.first_1 = first;
    this.second_1 = second;
  }
  protoOf(Pair).toString = function () {
    return '(' + toString_0(this.first_1) + ', ' + toString_0(this.second_1) + ')';
  };
  protoOf(Pair).component1_7eebsc_k$ = function () {
    return this.first_1;
  };
  protoOf(Pair).component2_7eebsb_k$ = function () {
    return this.second_1;
  };
  protoOf(Pair).hashCode = function () {
    var result = this.first_1 == null ? 0 : hashCode_0(this.first_1);
    result = imul(result, 31) + (this.second_1 == null ? 0 : hashCode_0(this.second_1)) | 0;
    return result;
  };
  protoOf(Pair).equals = function (other) {
    if (this === other)
      return true;
    if (!(other instanceof Pair))
      return false;
    if (!equals(this.first_1, other.first_1))
      return false;
    if (!equals(this.second_1, other.second_1))
      return false;
    return true;
  };
  function to(_this__u8e3s4, that) {
    return new Pair(_this__u8e3s4, that);
  }
  function r3($this, x) {
    return round(x * 1000) / 1000;
  }
  function parse($this, history) {
    var tmp = 0;
    var tmp_0 = history.length;
    var tmp_1 = booleanArray(tmp_0);
    while (tmp < tmp_0) {
      var tmp_2 = tmp;
      tmp_1[tmp_2] = charCodeAt(history, tmp_2) === _Char___init__impl__6a9atx(49);
      tmp = tmp + 1 | 0;
    }
    return tmp_1;
  }
  function lifeJson($this, life) {
    // Inline function 'kotlin.apply' call
    var this_0 = Json_instance.obj_2cqf_k$();
    // Inline function 'kotlin.collections.set' call
    var value = joinToString(life.did_1, '', VOID, VOID, VOID, VOID, Api$lifeJson$lambda);
    this_0.put_4fpzoq_k$('did', value);
    var tmp2 = 'strength';
    // Inline function 'kotlin.collections.map' call
    var this_1 = life.strength_1;
    // Inline function 'kotlin.collections.mapTo' call
    var destination = ArrayList_init_$Create$_0(this_1.length);
    var inductionVariable = 0;
    var last = this_1.length;
    while (inductionVariable < last) {
      var item = this_1[inductionVariable];
      inductionVariable = inductionVariable + 1 | 0;
      var tmp$ret$1 = r3(Api_instance, item);
      destination.add_utx5q5_k$(tmp$ret$1);
    }
    // Inline function 'kotlin.collections.set' call
    this_0.put_4fpzoq_k$(tmp2, destination);
    // Inline function 'kotlin.collections.map' call
    var this_2 = life.cost_1;
    // Inline function 'kotlin.collections.mapTo' call
    var destination_0 = ArrayList_init_$Create$_0(this_2.length);
    var inductionVariable_0 = 0;
    var last_0 = this_2.length;
    while (inductionVariable_0 < last_0) {
      var item_0 = this_2[inductionVariable_0];
      inductionVariable_0 = inductionVariable_0 + 1 | 0;
      var tmp$ret$5 = r3(Api_instance, item_0);
      destination_0.add_utx5q5_k$(tmp$ret$5);
    }
    // Inline function 'kotlin.collections.set' call
    this_0.put_4fpzoq_k$('cost', destination_0);
    // Inline function 'kotlin.collections.set' call
    var value_0 = life.get_stuck_iyqbn7_k$();
    this_0.put_4fpzoq_k$('stuck', value_0);
    var tmp2_0 = 'daysDone';
    // Inline function 'kotlin.collections.count' call
    var count = 0;
    var indexedObject = life.did_1;
    var inductionVariable_1 = 0;
    var last_1 = indexedObject.length;
    while (inductionVariable_1 < last_1) {
      var element = indexedObject[inductionVariable_1];
      inductionVariable_1 = inductionVariable_1 + 1 | 0;
      if (element) {
        count = count + 1 | 0;
      }
    }
    // Inline function 'kotlin.collections.set' call
    var value_1 = count;
    this_0.put_4fpzoq_k$(tmp2_0, value_1);
    return this_0;
  }
  function sam$kotlin_Comparator$0_0(function_0) {
    this.function_1 = function_0;
  }
  protoOf(sam$kotlin_Comparator$0_0).compare_bczr_k$ = function (a, b) {
    return this.function_1(a, b);
  };
  protoOf(sam$kotlin_Comparator$0_0).compare = function (a, b) {
    return this.compare_bczr_k$(a, b);
  };
  protoOf(sam$kotlin_Comparator$0_0).getFunctionDelegate_jtodtf_k$ = function () {
    return this.function_1;
  };
  protoOf(sam$kotlin_Comparator$0_0).equals = function (other) {
    var tmp;
    if (!(other == null) ? isInterface(other, Comparator) : false) {
      var tmp_0;
      if (!(other == null) ? isInterface(other, FunctionAdapter) : false) {
        tmp_0 = equals(this.getFunctionDelegate_jtodtf_k$(), other.getFunctionDelegate_jtodtf_k$());
      } else {
        tmp_0 = false;
      }
      tmp = tmp_0;
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(sam$kotlin_Comparator$0_0).hashCode = function () {
    return hashCode_0(this.getFunctionDelegate_jtodtf_k$());
  };
  function Api$predict$lambda($push) {
    return function (a, b) {
      // Inline function 'kotlin.comparisons.compareValuesBy' call
      // Inline function 'kotlin.math.abs' call
      var x = $push[b];
      var tmp = Math.abs(x);
      // Inline function 'kotlin.math.abs' call
      var x_0 = $push[a];
      var tmp$ret$3 = Math.abs(x_0);
      return compareValues(tmp, tmp$ret$3);
    };
  }
  function Api$lifeJson$lambda(it) {
    return it ? '1' : '0';
  }
  function cohort$share($n, $seed, beta, s) {
    var tmp0 = until(0, $n);
    var tmp$ret$0;
    $l$block: {
      // Inline function 'kotlin.collections.count' call
      var tmp;
      if (isInterface(tmp0, Collection)) {
        tmp = tmp0.isEmpty_y1axqb_k$();
      } else {
        tmp = false;
      }
      if (tmp) {
        tmp$ret$0 = 0;
        break $l$block;
      }
      var count = 0;
      var inductionVariable = tmp0.first_1;
      var last = tmp0.last_1;
      if (inductionVariable <= last)
        do {
          var element = inductionVariable;
          inductionVariable = inductionVariable + 1 | 0;
          var i = element;
          var rng = new Rng(imul($seed, 7919) + i | 0);
          if (Sim_instance.live_g6x0ey_k$(Sim_instance.person$default_lp1utb_k$(rng).copy$default_6s8l5d_k$(beta, VOID, VOID, VOID, VOID, VOID, VOID, VOID, VOID, VOID, s), rng).get_stuck_iyqbn7_k$()) {
            count = count + 1 | 0;
            checkCountOverflow(count);
          }
        }
         while (!(element === last));
      tmp$ret$0 = count;
    }
    return tmp$ret$0 / $n;
  }
  function Api() {
  }
  protoOf(Api).predict_mfa05q_k$ = function (history, startDow, committed) {
    var did = parse(this, history);
    var days = did.length;
    var out = Json_instance.obj_2cqf_k$();
    // Inline function 'kotlin.collections.set' call
    out.put_4fpzoq_k$('days', days);
    var streak = 0;
    var inductionVariable = days - 1 | 0;
    if (0 <= inductionVariable)
      $l$loop: do {
        var i = inductionVariable;
        inductionVariable = inductionVariable + -1 | 0;
        if (did[i]) {
          streak = streak + 1 | 0;
        } else
          break $l$loop;
      }
       while (0 <= inductionVariable);
    // Inline function 'kotlin.collections.set' call
    var value = streak;
    out.put_4fpzoq_k$('streak', value);
    // Inline function 'kotlin.collections.count' call
    var count = 0;
    var inductionVariable_0 = 0;
    var last = did.length;
    while (inductionVariable_0 < last) {
      var element = did[inductionVariable_0];
      inductionVariable_0 = inductionVariable_0 + 1 | 0;
      if (element) {
        count = count + 1 | 0;
      }
    }
    // Inline function 'kotlin.collections.set' call
    var value_0 = count;
    out.put_4fpzoq_k$('done', value_0);
    if (days >= 70) {
      // Inline function 'kotlin.collections.set' call
      var key = 'finished';
      out.put_4fpzoq_k$(key, true);
      // Inline function 'kotlin.collections.set' call
      var value_1 = Sim_instance.stuck_mh5dfc_k$(did);
      out.put_4fpzoq_k$('stuck', value_1);
    }
    var tmp0 = TrainedModel_getInstance().CHECKPOINTS_1;
    var tmp$ret$8;
    $l$block: {
      // Inline function 'kotlin.collections.lastOrNull' call
      var inductionVariable_1 = tmp0.length - 1 | 0;
      if (0 <= inductionVariable_1)
        do {
          var index = inductionVariable_1;
          inductionVariable_1 = inductionVariable_1 + -1 | 0;
          var element_0 = tmp0[index];
          if (element_0 <= days) {
            tmp$ret$8 = element_0;
            break $l$block;
          }
        }
         while (0 <= inductionVariable_1);
      tmp$ret$8 = null;
    }
    var cp = tmp$ret$8;
    if (cp == null) {
      var tmp2 = 'needMore';
      // Inline function 'kotlin.collections.set' call
      var value_2 = TrainedModel_getInstance().CHECKPOINTS_1[0] - days | 0;
      out.put_4fpzoq_k$(tmp2, value_2);
      return out.toString();
    }
    var model = TrainedModel_getInstance().MODELS_1.get_c1px32_k$(indexOf(TrainedModel_getInstance().CHECKPOINTS_1, cp));
    var x = Features_getInstance().of_zgb8ig_k$(did, cp, startDow, committed);
    // Inline function 'kotlin.collections.set' call
    var key_0 = 'checkpoint';
    out.put_4fpzoq_k$(key_0, cp);
    // Inline function 'kotlin.collections.set' call
    var value_3 = r3(this, model.predict_34abi6_k$(x));
    out.put_4fpzoq_k$('chance', value_3);
    var push = model.contributions_qkfxho_k$(x);
    // Inline function 'kotlin.apply' call
    var this_0 = Json_instance.arr_22qp_k$();
    // Inline function 'kotlin.collections.sortedByDescending' call
    var this_1 = get_indices(push);
    // Inline function 'kotlin.comparisons.compareByDescending' call
    var tmp = Api$predict$lambda(push);
    var tmp$ret$12 = new sam$kotlin_Comparator$0_0(tmp);
    var tmp$ret$13 = sortedWith(this_1, tmp$ret$12);
    var _iterator__ex2g4s = take(tmp$ret$13, 3).iterator_jk1svi_k$();
    while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var i_0 = _iterator__ex2g4s.next_20eer_k$();
      // Inline function 'kotlin.apply' call
      var this_2 = Json_instance.obj_2cqf_k$();
      // Inline function 'kotlin.collections.set' call
      var value_4 = Features_getInstance().NAMES_1.get_c1px32_k$(i_0);
      this_2.put_4fpzoq_k$('feature', value_4);
      // Inline function 'kotlin.collections.set' call
      var value_5 = Features_getInstance().LABELS_1.get_wei43m_k$(Features_getInstance().NAMES_1.get_c1px32_k$(i_0));
      this_2.put_4fpzoq_k$('label', value_5);
      // Inline function 'kotlin.collections.set' call
      var value_6 = r3(Api_instance, x[i_0]);
      this_2.put_4fpzoq_k$('value', value_6);
      // Inline function 'kotlin.collections.set' call
      var value_7 = r3(Api_instance, push[i_0]);
      this_2.put_4fpzoq_k$('push', value_7);
      // Inline function 'kotlin.collections.plusAssign' call
      this_0.add_utx5q5_k$(this_2);
    }
    // Inline function 'kotlin.collections.set' call
    out.put_4fpzoq_k$('reasons', this_0);
    return out.toString();
  };
  protoOf(Api).simulate_64ejv0_k$ = function (beta, stake, seed) {
    var rng = new Rng(seed);
    var p = Sim_instance.person$default_lp1utb_k$(rng).copy$default_6s8l5d_k$(beta, VOID, VOID, VOID, VOID, VOID, VOID, VOID, VOID, VOID, stake);
    return lifeJson(this, Sim_instance.live_g6x0ey_k$(p, rng)).toString();
  };
  protoOf(Api).cohort_7xuuq7_k$ = function (stake, n, seed) {
    // Inline function 'kotlin.collections.map' call
    var this_0 = numberRangeToNumber(3, 10);
    // Inline function 'kotlin.collections.mapTo' call
    var destination = ArrayList_init_$Create$_0(collectionSizeOrDefault(this_0, 10));
    var inductionVariable = this_0.first_1;
    var last = this_0.last_1;
    if (inductionVariable <= last)
      do {
        var item = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        var tmp$ret$0 = item / 10.0;
        destination.add_utx5q5_k$(tmp$ret$0);
      }
       while (!(item === last));
    var betas = destination;
    // Inline function 'kotlin.apply' call
    var this_1 = Json_instance.obj_2cqf_k$();
    // Inline function 'kotlin.collections.set' call
    this_1.put_4fpzoq_k$('beta', betas);
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination_0 = ArrayList_init_$Create$_0(collectionSizeOrDefault(betas, 10));
    var _iterator__ex2g4s = betas.iterator_jk1svi_k$();
    while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var item_0 = _iterator__ex2g4s.next_20eer_k$();
      var tmp$ret$4 = r3(Api_instance, cohort$share(n, seed, item_0, 0.0));
      destination_0.add_utx5q5_k$(tmp$ret$4);
    }
    // Inline function 'kotlin.collections.set' call
    this_1.put_4fpzoq_k$('without', destination_0);
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination_1 = ArrayList_init_$Create$_0(collectionSizeOrDefault(betas, 10));
    var _iterator__ex2g4s_0 = betas.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_0.hasNext_bitz1p_k$()) {
      var item_1 = _iterator__ex2g4s_0.next_20eer_k$();
      var tmp$ret$8 = r3(Api_instance, cohort$share(n, seed, item_1, stake));
      destination_1.add_utx5q5_k$(tmp$ret$8);
    }
    // Inline function 'kotlin.collections.set' call
    this_1.put_4fpzoq_k$('with', destination_1);
    // Inline function 'kotlin.collections.set' call
    this_1.put_4fpzoq_k$('n', n);
    return this_1.toString();
  };
  protoOf(Api).trainAgain_3c8ke0_k$ = function (n, seed) {
    var train = Sim_instance.population$default_l3k26h_k$(n, seed);
    var test = Sim_instance.population$default_l3k26h_k$(n / 2 | 0, seed + 1 | 0);
    var d = 21;
    var tmp = Logistic_instance;
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination = ArrayList_init_$Create$_0(collectionSizeOrDefault(train, 10));
    var _iterator__ex2g4s = train.iterator_jk1svi_k$();
    while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var item = _iterator__ex2g4s.next_20eer_k$();
      var tmp$ret$0 = Features_getInstance().of_sa745u_k$(item, d);
      destination.add_utx5q5_k$(tmp$ret$0);
    }
    var tmp_0 = destination;
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination_0 = ArrayList_init_$Create$_0(collectionSizeOrDefault(train, 10));
    var _iterator__ex2g4s_0 = train.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_0.hasNext_bitz1p_k$()) {
      var item_0 = _iterator__ex2g4s_0.next_20eer_k$();
      var tmp$ret$3 = item_0.get_stuck_iyqbn7_k$();
      destination_0.add_utx5q5_k$(tmp$ret$3);
    }
    var model = tmp.fit$default_wkws6c_k$(tmp_0, destination_0);
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination_1 = ArrayList_init_$Create$_0(collectionSizeOrDefault(test, 10));
    var _iterator__ex2g4s_1 = test.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_1.hasNext_bitz1p_k$()) {
      var item_1 = _iterator__ex2g4s_1.next_20eer_k$();
      var tmp$ret$6 = Features_getInstance().of_sa745u_k$(item_1, d);
      destination_1.add_utx5q5_k$(tmp$ret$6);
    }
    var x = destination_1;
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination_2 = ArrayList_init_$Create$_0(collectionSizeOrDefault(test, 10));
    var _iterator__ex2g4s_2 = test.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_2.hasNext_bitz1p_k$()) {
      var item_2 = _iterator__ex2g4s_2.next_20eer_k$();
      var tmp$ret$9 = item_2.get_stuck_iyqbn7_k$();
      destination_2.add_utx5q5_k$(tmp$ret$9);
    }
    var y = destination_2;
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination_3 = ArrayList_init_$Create$_0(collectionSizeOrDefault(x, 10));
    var _iterator__ex2g4s_3 = x.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_3.hasNext_bitz1p_k$()) {
      var item_3 = _iterator__ex2g4s_3.next_20eer_k$();
      var tmp$ret$12 = model.predict_34abi6_k$(item_3);
      destination_3.add_utx5q5_k$(tmp$ret$12);
    }
    var p = destination_3;
    // Inline function 'kotlin.apply' call
    var this_0 = Json_instance.obj_2cqf_k$();
    // Inline function 'kotlin.collections.set' call
    this_0.put_4fpzoq_k$('train', n);
    // Inline function 'kotlin.collections.set' call
    var value = n / 2 | 0;
    this_0.put_4fpzoq_k$('test', value);
    // Inline function 'kotlin.collections.set' call
    var value_0 = r3(Api_instance, Metrics_instance.auc_1axuw_k$(p, y));
    this_0.put_4fpzoq_k$('auc', value_0);
    var tmp2 = 'baselineAuc';
    var tmp_1 = Api_instance;
    var tmp_2 = Metrics_instance;
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination_4 = ArrayList_init_$Create$_0(collectionSizeOrDefault(x, 10));
    var _iterator__ex2g4s_4 = x.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_4.hasNext_bitz1p_k$()) {
      var item_4 = _iterator__ex2g4s_4.next_20eer_k$();
      var tmp$ret$18 = item_4[0];
      destination_4.add_utx5q5_k$(tmp$ret$18);
    }
    // Inline function 'kotlin.collections.set' call
    var value_1 = r3(tmp_1, tmp_2.auc_1axuw_k$(destination_4, y));
    this_0.put_4fpzoq_k$(tmp2, value_1);
    var tmp2_0 = 'accuracy';
    var tmp_3 = Api_instance;
    var tmp_4 = Metrics_instance;
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination_5 = ArrayList_init_$Create$_0(collectionSizeOrDefault(p, 10));
    var _iterator__ex2g4s_5 = p.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_5.hasNext_bitz1p_k$()) {
      var item_5 = _iterator__ex2g4s_5.next_20eer_k$();
      var tmp$ret$22 = item_5 >= 0.5;
      destination_5.add_utx5q5_k$(tmp$ret$22);
    }
    // Inline function 'kotlin.collections.set' call
    var value_2 = r3(tmp_3, tmp_4.accuracy_qzkcyv_k$(destination_5, y));
    this_0.put_4fpzoq_k$(tmp2_0, value_2);
    var tmp2_1 = 'stuckShare';
    var tmp_5 = Api_instance;
    var tmp$ret$26;
    $l$block: {
      // Inline function 'kotlin.collections.count' call
      var tmp_6;
      if (isInterface(y, Collection)) {
        tmp_6 = y.isEmpty_y1axqb_k$();
      } else {
        tmp_6 = false;
      }
      if (tmp_6) {
        tmp$ret$26 = 0;
        break $l$block;
      }
      var count = 0;
      var _iterator__ex2g4s_6 = y.iterator_jk1svi_k$();
      while (_iterator__ex2g4s_6.hasNext_bitz1p_k$()) {
        var element = _iterator__ex2g4s_6.next_20eer_k$();
        if (element) {
          count = count + 1 | 0;
          checkCountOverflow(count);
        }
      }
      tmp$ret$26 = count;
    }
    // Inline function 'kotlin.collections.set' call
    var value_3 = r3(tmp_5, tmp$ret$26 / y.get_size_woubt6_k$());
    this_0.put_4fpzoq_k$(tmp2_1, value_3);
    // Inline function 'kotlin.apply' call
    var this_1 = Json_instance.obj_2cqf_k$();
    // Inline function 'kotlin.collections.forEachIndexed' call
    var index = 0;
    var _iterator__ex2g4s_7 = Features_getInstance().NAMES_1.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_7.hasNext_bitz1p_k$()) {
      var item_6 = _iterator__ex2g4s_7.next_20eer_k$();
      var _unary__edvuaz = index;
      index = _unary__edvuaz + 1 | 0;
      var i = checkIndexOverflow(_unary__edvuaz);
      // Inline function 'kotlin.collections.set' call
      var value_4 = r3(Api_instance, model.weights_1[i]);
      this_1.put_4fpzoq_k$(item_6, value_4);
    }
    // Inline function 'kotlin.collections.set' call
    this_0.put_4fpzoq_k$('weights', this_1);
    return this_0.toString();
  };
  protoOf(Api).modelInfo_x99zex_k$ = function () {
    // Inline function 'kotlin.apply' call
    var this_0 = Json_instance.obj_2cqf_k$();
    var tmp2 = 'checkpoints';
    // Inline function 'kotlin.collections.set' call
    var value = toList(TrainedModel_getInstance().CHECKPOINTS_1);
    this_0.put_4fpzoq_k$(tmp2, value);
    var tmp2_0 = 'features';
    // Inline function 'kotlin.collections.map' call
    var this_1 = Features_getInstance().NAMES_1;
    // Inline function 'kotlin.collections.mapTo' call
    var destination = ArrayList_init_$Create$_0(collectionSizeOrDefault(this_1, 10));
    var _iterator__ex2g4s = this_1.iterator_jk1svi_k$();
    while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
      var item = _iterator__ex2g4s.next_20eer_k$();
      var tmp$ret$1 = Features_getInstance().LABELS_1.get_wei43m_k$(item);
      destination.add_utx5q5_k$(tmp$ret$1);
    }
    // Inline function 'kotlin.collections.set' call
    this_0.put_4fpzoq_k$(tmp2_0, destination);
    var tmp2_1 = 'weights21';
    // Inline function 'kotlin.collections.map' call
    var this_2 = TrainedModel_getInstance().MODELS_1.get_c1px32_k$(2).weights_1;
    // Inline function 'kotlin.collections.mapTo' call
    var destination_0 = ArrayList_init_$Create$_0(this_2.length);
    var inductionVariable = 0;
    var last = this_2.length;
    while (inductionVariable < last) {
      var item_0 = this_2[inductionVariable];
      inductionVariable = inductionVariable + 1 | 0;
      var tmp$ret$5 = r3(Api_instance, item_0);
      destination_0.add_utx5q5_k$(tmp$ret$5);
    }
    // Inline function 'kotlin.collections.set' call
    this_0.put_4fpzoq_k$(tmp2_1, destination_0);
    return this_0.toString();
  };
  var Api_instance;
  function Api_getInstance() {
    return Api_instance;
  }
  function Features() {
    Features_instance = this;
    this.NAMES_1 = listOf_0(['rate', 'lastWeek', 'trend', 'streak', 'longest', 'doubleMiss', 'weekendGap', 'committed']);
    this.LABELS_1 = mapOf([to('rate', 'days done so far'), to('lastWeek', 'days done in the last week'), to('trend', 'trend: last week vs first week'), to('streak', 'current streak'), to('longest', 'longest streak'), to('doubleMiss', 'missed two days in a row'), to('weekendGap', 'weekends slipping'), to('committed', 'commitment device')]);
  }
  protoOf(Features).of_zgb8ig_k$ = function (did, days, startDow, committed) {
    // Inline function 'kotlin.require' call
    if (!(1 <= days ? days <= did.length : false)) {
      var message = 'need ' + days + ' days, have ' + did.length;
      throw IllegalArgumentException_init_$Create$_0(toString_1(message));
    }
    // Inline function 'kotlin.collections.map' call
    var this_0 = until(0, days);
    // Inline function 'kotlin.collections.mapTo' call
    var destination = ArrayList_init_$Create$_0(collectionSizeOrDefault(this_0, 10));
    var inductionVariable = this_0.first_1;
    var last = this_0.last_1;
    if (inductionVariable <= last)
      do {
        var item = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        var tmp$ret$2 = did[item];
        destination.add_utx5q5_k$(tmp$ret$2);
      }
       while (!(item === last));
    var d = destination;
    var tmp$ret$5;
    $l$block: {
      // Inline function 'kotlin.collections.count' call
      var tmp;
      if (isInterface(d, Collection)) {
        tmp = d.isEmpty_y1axqb_k$();
      } else {
        tmp = false;
      }
      if (tmp) {
        tmp$ret$5 = 0;
        break $l$block;
      }
      var count = 0;
      var _iterator__ex2g4s = d.iterator_jk1svi_k$();
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var element = _iterator__ex2g4s.next_20eer_k$();
        if (element) {
          count = count + 1 | 0;
          checkCountOverflow(count);
        }
      }
      tmp$ret$5 = count;
    }
    var done = tmp$ret$5;
    // Inline function 'kotlin.comparisons.minOf' call
    var wk = Math.min(7, days);
    var tmp0 = take(d, wk);
    var tmp$ret$8;
    $l$block_0: {
      // Inline function 'kotlin.collections.count' call
      var tmp_0;
      if (isInterface(tmp0, Collection)) {
        tmp_0 = tmp0.isEmpty_y1axqb_k$();
      } else {
        tmp_0 = false;
      }
      if (tmp_0) {
        tmp$ret$8 = 0;
        break $l$block_0;
      }
      var count_0 = 0;
      var _iterator__ex2g4s_0 = tmp0.iterator_jk1svi_k$();
      while (_iterator__ex2g4s_0.hasNext_bitz1p_k$()) {
        var element_0 = _iterator__ex2g4s_0.next_20eer_k$();
        if (element_0) {
          count_0 = count_0 + 1 | 0;
          checkCountOverflow(count_0);
        }
      }
      tmp$ret$8 = count_0;
    }
    var first = tmp$ret$8 / wk;
    var tmp0_0 = takeLast(d, wk);
    var tmp$ret$10;
    $l$block_1: {
      // Inline function 'kotlin.collections.count' call
      var tmp_1;
      if (isInterface(tmp0_0, Collection)) {
        tmp_1 = tmp0_0.isEmpty_y1axqb_k$();
      } else {
        tmp_1 = false;
      }
      if (tmp_1) {
        tmp$ret$10 = 0;
        break $l$block_1;
      }
      var count_1 = 0;
      var _iterator__ex2g4s_1 = tmp0_0.iterator_jk1svi_k$();
      while (_iterator__ex2g4s_1.hasNext_bitz1p_k$()) {
        var element_1 = _iterator__ex2g4s_1.next_20eer_k$();
        if (element_1) {
          count_1 = count_1 + 1 | 0;
          checkCountOverflow(count_1);
        }
      }
      tmp$ret$10 = count_1;
    }
    var last_0 = tmp$ret$10 / wk;
    var streak = 0;
    var inductionVariable_0 = days - 1 | 0;
    if (0 <= inductionVariable_0)
      $l$loop: do {
        var i = inductionVariable_0;
        inductionVariable_0 = inductionVariable_0 + -1 | 0;
        if (d.get_c1px32_k$(i)) {
          streak = streak + 1 | 0;
        } else
          break $l$loop;
      }
       while (0 <= inductionVariable_0);
    var longest = 0;
    var run = 0;
    var _iterator__ex2g4s_2 = d.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_2.hasNext_bitz1p_k$()) {
      var x = _iterator__ex2g4s_2.next_20eer_k$();
      run = x ? run + 1 | 0 : 0;
      if (run > longest)
        longest = run;
    }
    var doubles = 0;
    var inductionVariable_1 = 1;
    if (inductionVariable_1 < days)
      do {
        var i_0 = inductionVariable_1;
        inductionVariable_1 = inductionVariable_1 + 1 | 0;
        if (!d.get_c1px32_k$(i_0) && !d.get_c1px32_k$(i_0 - 1 | 0)) {
          doubles = doubles + 1 | 0;
        }
      }
       while (inductionVariable_1 < days);
    var wkDone = 0;
    var wkN = 0;
    var weDone = 0;
    var weN = 0;
    var inductionVariable_2 = 0;
    if (inductionVariable_2 < days)
      do {
        var i_1 = inductionVariable_2;
        inductionVariable_2 = inductionVariable_2 + 1 | 0;
        var weekend = ((startDow + i_1 | 0) % 7 | 0) >= 5;
        if (weekend) {
          weN = weN + 1 | 0;
          if (d.get_c1px32_k$(i_1)) {
            weDone = weDone + 1 | 0;
          }
        } else {
          wkN = wkN + 1 | 0;
          if (d.get_c1px32_k$(i_1)) {
            wkDone = wkDone + 1 | 0;
          }
        }
      }
       while (inductionVariable_2 < days);
    var gap = wkN > 0 && weN > 0 ? wkDone / wkN - weDone / weN : 0.0;
    // Inline function 'kotlin.doubleArrayOf' call
    return new Float64Array([done / days, last_0, last_0 - first, streak / 7.0, longest / 7.0, doubles * 7.0 / days, gap, committed ? 1.0 : 0.0]);
  };
  protoOf(Features).of_sa745u_k$ = function (life, days) {
    return this.of_zgb8ig_k$(life.did_1, days, life.person_1.startDow_1, life.person_1.stake_1 > 0);
  };
  var Features_instance;
  function Features_getInstance() {
    if (Features_instance == null)
      new Features();
    return Features_instance;
  }
  function Obj() {
    LinkedHashMap_init_$Init$(this);
  }
  protoOf(Obj).toString = function () {
    return Json_instance.write_qltw80_k$(this, 0, 0);
  };
  function Arr() {
    ArrayList_init_$Init$(this);
  }
  protoOf(Arr).toString = function () {
    return Json_instance.write_qltw80_k$(this, 0, 0);
  };
  function num($this, d) {
    if (isNaN_0(d) || isInfinite(d))
      return 'null';
    var tmp;
    // Inline function 'kotlin.math.floor' call
    if (d === Math.floor(d)) {
      // Inline function 'kotlin.math.abs' call
      tmp = Math.abs(d) < 1.0E15;
    } else {
      tmp = false;
    }
    if (tmp)
      return numberToLong(d).toString() + '.0';
    return d.toString();
  }
  function Json$write$lambda($nl, $sep, $indent, $level) {
    return function (_destruct__k2r9zo) {
      // Inline function 'kotlin.collections.component1' call
      var k = _destruct__k2r9zo.get_key_18j28a_k$();
      // Inline function 'kotlin.collections.component2' call
      var x = _destruct__k2r9zo.get_value_j01efc_k$();
      return $nl + Json_instance.str_n8r593_k$(toString_0(k)) + $sep + Json_instance.write_qltw80_k$(x, $indent, $level + 1 | 0);
    };
  }
  function Json$write$lambda_0(it) {
    return Json_instance.write_qltw80_k$(it, 0, 0);
  }
  function Json$write$lambda_1($nl, $indent, $level) {
    return function (it) {
      return $nl + Json_instance.write_qltw80_k$(it, $indent, $level + 1 | 0);
    };
  }
  function Json$write$lambda_2(it) {
    return num(Json_instance, it);
  }
  function Json() {
  }
  protoOf(Json).obj_2cqf_k$ = function () {
    return new Obj();
  };
  protoOf(Json).arr_22qp_k$ = function () {
    return new Arr();
  };
  protoOf(Json).str_n8r593_k$ = function (s) {
    // Inline function 'kotlin.text.buildString' call
    // Inline function 'kotlin.apply' call
    var this_0 = StringBuilder_init_$Create$_0();
    this_0.append_58al37_k$(_Char___init__impl__6a9atx(34));
    var inductionVariable = 0;
    var last = s.length;
    while (inductionVariable < last) {
      var ch = charCodeAt(s, inductionVariable);
      inductionVariable = inductionVariable + 1 | 0;
      if (ch === _Char___init__impl__6a9atx(34))
        this_0.append_22ad7x_k$('\\"');
      else if (ch === _Char___init__impl__6a9atx(92))
        this_0.append_22ad7x_k$('\\\\');
      else if (ch === _Char___init__impl__6a9atx(10))
        this_0.append_22ad7x_k$('\\n');
      else if (Char__compareTo_impl_ypi4mb(ch, _Char___init__impl__6a9atx(32)) < 0) {
        // Inline function 'kotlin.code' call
        var tmp$ret$0 = Char__toInt_impl_vasixd(ch);
        this_0.append_22ad7x_k$('\\u' + padStart(toString_2(tmp$ret$0, 16), 4, _Char___init__impl__6a9atx(48)));
      } else
        this_0.append_58al37_k$(ch);
    }
    this_0.append_58al37_k$(_Char___init__impl__6a9atx(34));
    return this_0.toString();
  };
  protoOf(Json).write_qltw80_k$ = function (v, indent, level) {
    var nl = indent > 0 ? '\n' + repeat(' ', imul(indent, level + 1 | 0)) : '';
    var end = indent > 0 ? '\n' + repeat(' ', imul(indent, level)) : '';
    var sep = indent > 0 ? ': ' : ':';
    var tmp;
    if (v == null) {
      tmp = 'null';
    } else {
      if (typeof v === 'string') {
        tmp = this.str_n8r593_k$(v);
      } else {
        if (typeof v === 'boolean') {
          tmp = v.toString();
        } else {
          if (typeof v === 'number') {
            tmp = v.toString();
          } else {
            if (typeof v === 'number') {
              tmp = num(this, v);
            } else {
              if (isInterface(v, KtMap)) {
                var tmp_0;
                if (v.isEmpty_y1axqb_k$()) {
                  tmp_0 = '{}';
                } else {
                  var tmp_1 = v.get_entries_p20ztl_k$();
                  var tmp_2 = end + '}';
                  tmp_0 = joinToString_2(tmp_1, ',', '{', tmp_2, VOID, VOID, Json$write$lambda(nl, sep, indent, level));
                }
                tmp = tmp_0;
              } else {
                if (isInterface(v, KtList)) {
                  var tmp_3;
                  if (v.isEmpty_y1axqb_k$()) {
                    tmp_3 = '[]';
                  } else {
                    var tmp$ret$0;
                    $l$block_0: {
                      // Inline function 'kotlin.collections.all' call
                      var tmp_4;
                      if (isInterface(v, Collection)) {
                        tmp_4 = v.isEmpty_y1axqb_k$();
                      } else {
                        tmp_4 = false;
                      }
                      if (tmp_4) {
                        tmp$ret$0 = true;
                        break $l$block_0;
                      }
                      var _iterator__ex2g4s = v.iterator_jk1svi_k$();
                      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
                        var element = _iterator__ex2g4s.next_20eer_k$();
                        var tmp_5;
                        if (!(!(element == null) ? isInterface(element, KtMap) : false)) {
                          tmp_5 = !(!(element == null) ? isInterface(element, KtList) : false);
                        } else {
                          tmp_5 = false;
                        }
                        if (!tmp_5) {
                          tmp$ret$0 = false;
                          break $l$block_0;
                        }
                      }
                      tmp$ret$0 = true;
                    }
                    if (tmp$ret$0) {
                      tmp_3 = joinToString_2(v, ', ', '[', ']', VOID, VOID, Json$write$lambda_0);
                    } else {
                      var tmp_6 = end + ']';
                      tmp_3 = joinToString_2(v, ',', '[', tmp_6, VOID, VOID, Json$write$lambda_1(nl, indent, level));
                    }
                  }
                  tmp = tmp_3;
                } else {
                  if (isDoubleArray(v)) {
                    tmp = joinToString_0(v, ', ', '[', ']', VOID, VOID, Json$write$lambda_2);
                  } else {
                    tmp = this.str_n8r593_k$(toString_1(v));
                  }
                }
              }
            }
          }
        }
      }
    }
    return tmp;
  };
  var Json_instance;
  function Json_getInstance() {
    return Json_instance;
  }
  function LogisticModel(mean, sd, weights, bias) {
    this.mean_1 = mean;
    this.sd_1 = sd;
    this.weights_1 = weights;
    this.bias_1 = bias;
  }
  protoOf(LogisticModel).logit_gwi4ig_k$ = function (x) {
    var z = this.bias_1;
    var inductionVariable = 0;
    var last = x.length - 1 | 0;
    if (inductionVariable <= last)
      do {
        var i = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        z = z + this.weights_1[i] * (x[i] - this.mean_1[i]) / this.sd_1[i];
      }
       while (inductionVariable <= last);
    return z;
  };
  protoOf(LogisticModel).predict_34abi6_k$ = function (x) {
    return sigmoid(this.logit_gwi4ig_k$(x));
  };
  protoOf(LogisticModel).contributions_qkfxho_k$ = function (x) {
    var tmp = 0;
    var tmp_0 = x.length;
    var tmp_1 = new Float64Array(tmp_0);
    while (tmp < tmp_0) {
      var tmp_2 = tmp;
      tmp_1[tmp_2] = this.weights_1[tmp_2] * (x[tmp_2] - this.mean_1[tmp_2]) / this.sd_1[tmp_2];
      tmp = tmp + 1 | 0;
    }
    return tmp_1;
  };
  function sigmoid(z) {
    var tmp;
    if (z >= 0) {
      // Inline function 'kotlin.math.exp' call
      var x = -z;
      tmp = 1 / (1 + Math.exp(x));
    } else {
      // Inline function 'kotlin.math.exp' call
      // Inline function 'kotlin.let' call
      var it = Math.exp(z);
      tmp = it / (1 + it);
    }
    return tmp;
  }
  function Logistic() {
  }
  protoOf(Logistic).fit_owdcbn_k$ = function (x, y, l2, iterations) {
    var n = x.get_size_woubt6_k$();
    var k = x.get_c1px32_k$(0).length;
    var tmp = 0;
    var tmp_0 = new Float64Array(k);
    while (tmp < k) {
      var tmp_1 = tmp;
      // Inline function 'kotlin.collections.sumOf' call
      var sum = 0;
      var _iterator__ex2g4s = x.iterator_jk1svi_k$();
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var element = _iterator__ex2g4s.next_20eer_k$();
        var tmp_2 = sum;
        sum = tmp_2 + element[tmp_1];
      }
      tmp_0[tmp_1] = sum / n;
      tmp = tmp + 1 | 0;
    }
    var mean = tmp_0;
    var tmp_3 = 0;
    var tmp_4 = new Float64Array(k);
    while (tmp_3 < k) {
      var tmp_5 = tmp_3;
      // Inline function 'kotlin.collections.sumOf' call
      var sum_0 = 0;
      var _iterator__ex2g4s_0 = x.iterator_jk1svi_k$();
      while (_iterator__ex2g4s_0.hasNext_bitz1p_k$()) {
        var element_0 = _iterator__ex2g4s_0.next_20eer_k$();
        var tmp_6 = sum_0;
        sum_0 = tmp_6 + (element_0[tmp_5] - mean[tmp_5]) * (element_0[tmp_5] - mean[tmp_5]);
      }
      // Inline function 'kotlin.math.sqrt' call
      var x_0 = sum_0 / n;
      var s = Math.sqrt(x_0);
      tmp_4[tmp_5] = s < 1.0E-9 ? 1.0 : s;
      tmp_3 = tmp_3 + 1 | 0;
    }
    var sd = tmp_4;
    // Inline function 'kotlin.collections.map' call
    // Inline function 'kotlin.collections.mapTo' call
    var destination = ArrayList_init_$Create$_0(collectionSizeOrDefault(x, 10));
    var _iterator__ex2g4s_1 = x.iterator_jk1svi_k$();
    while (_iterator__ex2g4s_1.hasNext_bitz1p_k$()) {
      var item = _iterator__ex2g4s_1.next_20eer_k$();
      var tmp_7 = 0;
      var tmp_8 = k + 1 | 0;
      var tmp_9 = new Float64Array(tmp_8);
      while (tmp_7 < tmp_8) {
        var tmp_10 = tmp_7;
        tmp_9[tmp_10] = tmp_10 === 0 ? 1.0 : (item[tmp_10 - 1 | 0] - mean[tmp_10 - 1 | 0]) / sd[tmp_10 - 1 | 0];
        tmp_7 = tmp_7 + 1 | 0;
      }
      destination.add_utx5q5_k$(tmp_9);
    }
    var z = destination;
    var beta = new Float64Array(k + 1 | 0);
    // Inline function 'kotlin.repeat' call
    var inductionVariable = 0;
    if (inductionVariable < iterations)
      do {
        var index = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        var grad = new Float64Array(k + 1 | 0);
        var tmp_11 = 0;
        var tmp_12 = k + 1 | 0;
        // Inline function 'kotlin.arrayOfNulls' call
        var tmp_13 = Array(tmp_12);
        while (tmp_11 < tmp_12) {
          tmp_13[tmp_11] = new Float64Array(k + 1 | 0);
          tmp_11 = tmp_11 + 1 | 0;
        }
        var hess = tmp_13;
        var inductionVariable_0 = 0;
        if (inductionVariable_0 < n)
          do {
            var i = inductionVariable_0;
            inductionVariable_0 = inductionVariable_0 + 1 | 0;
            var zi = z.get_c1px32_k$(i);
            var eta = 0.0;
            var inductionVariable_1 = 0;
            if (inductionVariable_1 <= k)
              do {
                var j = inductionVariable_1;
                inductionVariable_1 = inductionVariable_1 + 1 | 0;
                eta = eta + beta[j] * zi[j];
              }
               while (!(j === k));
            var p = sigmoid(eta);
            var r = (y.get_c1px32_k$(i) ? 1.0 : 0.0) - p;
            var w = p * (1 - p);
            var inductionVariable_2 = 0;
            if (inductionVariable_2 <= k)
              do {
                var a = inductionVariable_2;
                inductionVariable_2 = inductionVariable_2 + 1 | 0;
                var _index_0__fvwizt = a;
                grad[_index_0__fvwizt] = grad[_index_0__fvwizt] + r * zi[a];
                var wa = w * zi[a];
                var inductionVariable_3 = a;
                if (inductionVariable_3 <= k)
                  do {
                    var b = inductionVariable_3;
                    inductionVariable_3 = inductionVariable_3 + 1 | 0;
                    var _array__4zh2yp = hess[a];
                    var _index_0__fvwizt_0 = b;
                    _array__4zh2yp[_index_0__fvwizt_0] = _array__4zh2yp[_index_0__fvwizt_0] + wa * zi[b];
                  }
                   while (!(b === k));
              }
               while (!(a === k));
          }
           while (inductionVariable_0 < n);
        var inductionVariable_4 = 0;
        if (inductionVariable_4 <= k)
          do {
            var a_0 = inductionVariable_4;
            inductionVariable_4 = inductionVariable_4 + 1 | 0;
            var inductionVariable_5 = 0;
            if (inductionVariable_5 < a_0)
              do {
                var b_0 = inductionVariable_5;
                inductionVariable_5 = inductionVariable_5 + 1 | 0;
                hess[a_0][b_0] = hess[b_0][a_0];
              }
               while (inductionVariable_5 < a_0);
          }
           while (!(a_0 === k));
        var inductionVariable_6 = 1;
        if (inductionVariable_6 <= k)
          do {
            var a_1 = inductionVariable_6;
            inductionVariable_6 = inductionVariable_6 + 1 | 0;
            var _index_0__fvwizt_1 = a_1;
            grad[_index_0__fvwizt_1] = grad[_index_0__fvwizt_1] - l2 * beta[a_1];
            var _array__4zh2yp_0 = hess[a_1];
            var _index_0__fvwizt_2 = a_1;
            _array__4zh2yp_0[_index_0__fvwizt_2] = _array__4zh2yp_0[_index_0__fvwizt_2] + l2;
          }
           while (!(a_1 === k));
        var step = Logistic_instance.solve_m7lx9j_k$(hess, grad);
        var biggest = 0.0;
        var inductionVariable_7 = 0;
        if (inductionVariable_7 <= k)
          do {
            var j_0 = inductionVariable_7;
            inductionVariable_7 = inductionVariable_7 + 1 | 0;
            var _index_0__fvwizt_3 = j_0;
            beta[_index_0__fvwizt_3] = beta[_index_0__fvwizt_3] + step[j_0];
            var tmp0 = biggest;
            // Inline function 'kotlin.math.abs' call
            var x_1 = step[j_0];
            // Inline function 'kotlin.comparisons.maxOf' call
            var b_1 = Math.abs(x_1);
            biggest = Math.max(tmp0, b_1);
          }
           while (!(j_0 === k));
        if (biggest < 1.0E-10)
          return new LogisticModel(mean, sd, copyOfRange(beta, 1, k + 1 | 0), beta[0]);
      }
       while (inductionVariable < iterations);
    return new LogisticModel(mean, sd, copyOfRange(beta, 1, k + 1 | 0), beta[0]);
  };
  protoOf(Logistic).fit$default_wkws6c_k$ = function (x, y, l2, iterations, $super) {
    l2 = l2 === VOID ? 1.0 : l2;
    iterations = iterations === VOID ? 25 : iterations;
    return $super === VOID ? this.fit_owdcbn_k$(x, y, l2, iterations) : $super.fit_owdcbn_k$.call(this, x, y, l2, iterations);
  };
  protoOf(Logistic).solve_m7lx9j_k$ = function (a0, b0) {
    var n = b0.length;
    var tmp = 0;
    // Inline function 'kotlin.arrayOfNulls' call
    var tmp_0 = Array(n);
    while (tmp < n) {
      var tmp_1 = tmp;
      // Inline function 'kotlin.collections.copyOf' call
      // Inline function 'kotlin.js.asDynamic' call
      tmp_0[tmp_1] = a0[tmp_1].slice();
      tmp = tmp + 1 | 0;
    }
    var a = tmp_0;
    // Inline function 'kotlin.collections.copyOf' call
    // Inline function 'kotlin.js.asDynamic' call
    var b = b0.slice();
    var inductionVariable = 0;
    if (inductionVariable < n)
      do {
        var c = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        var p = c;
        var inductionVariable_0 = c + 1 | 0;
        if (inductionVariable_0 < n)
          do {
            var r = inductionVariable_0;
            inductionVariable_0 = inductionVariable_0 + 1 | 0;
            // Inline function 'kotlin.math.abs' call
            var x = a[r][c];
            var tmp_2 = Math.abs(x);
            // Inline function 'kotlin.math.abs' call
            var x_0 = a[p][c];
            if (tmp_2 > Math.abs(x_0))
              p = r;
          }
           while (inductionVariable_0 < n);
        var tmp_3 = a[c];
        a[c] = a[p];
        a[p] = tmp_3;
        var tb = b[c];
        b[c] = b[p];
        b[p] = tb;
        var inductionVariable_1 = c + 1 | 0;
        if (inductionVariable_1 < n)
          do {
            var r_0 = inductionVariable_1;
            inductionVariable_1 = inductionVariable_1 + 1 | 0;
            var f = a[r_0][c] / a[c][c];
            var inductionVariable_2 = c;
            if (inductionVariable_2 < n)
              do {
                var j = inductionVariable_2;
                inductionVariable_2 = inductionVariable_2 + 1 | 0;
                var _array__4zh2yp = a[r_0];
                _array__4zh2yp[j] = _array__4zh2yp[j] - f * a[c][j];
              }
               while (inductionVariable_2 < n);
            b[r_0] = b[r_0] - f * b[c];
          }
           while (inductionVariable_1 < n);
      }
       while (inductionVariable < n);
    var x_1 = new Float64Array(n);
    var inductionVariable_3 = n - 1 | 0;
    if (0 <= inductionVariable_3)
      do {
        var r_1 = inductionVariable_3;
        inductionVariable_3 = inductionVariable_3 + -1 | 0;
        var s = b[r_1];
        var inductionVariable_4 = r_1 + 1 | 0;
        if (inductionVariable_4 < n)
          do {
            var j_0 = inductionVariable_4;
            inductionVariable_4 = inductionVariable_4 + 1 | 0;
            s = s - a[r_1][j_0] * x_1[j_0];
          }
           while (inductionVariable_4 < n);
        x_1[r_1] = s / a[r_1][r_1];
      }
       while (0 <= inductionVariable_3);
    return x_1;
  };
  var Logistic_instance;
  function Logistic_getInstance() {
    return Logistic_instance;
  }
  function sam$kotlin_Comparator$0_1(function_0) {
    this.function_1 = function_0;
  }
  protoOf(sam$kotlin_Comparator$0_1).compare_bczr_k$ = function (a, b) {
    return this.function_1(a, b);
  };
  protoOf(sam$kotlin_Comparator$0_1).compare = function (a, b) {
    return this.compare_bczr_k$(a, b);
  };
  protoOf(sam$kotlin_Comparator$0_1).getFunctionDelegate_jtodtf_k$ = function () {
    return this.function_1;
  };
  protoOf(sam$kotlin_Comparator$0_1).equals = function (other) {
    var tmp;
    if (!(other == null) ? isInterface(other, Comparator) : false) {
      var tmp_0;
      if (!(other == null) ? isInterface(other, FunctionAdapter) : false) {
        tmp_0 = equals(this.getFunctionDelegate_jtodtf_k$(), other.getFunctionDelegate_jtodtf_k$());
      } else {
        tmp_0 = false;
      }
      tmp = tmp_0;
    } else {
      tmp = false;
    }
    return tmp;
  };
  protoOf(sam$kotlin_Comparator$0_1).hashCode = function () {
    return hashCode_0(this.getFunctionDelegate_jtodtf_k$());
  };
  function Metrics$auc$lambda($score) {
    return function (a, b) {
      // Inline function 'kotlin.comparisons.compareValuesBy' call
      var tmp = $score.get_c1px32_k$(a);
      var tmp$ret$1 = $score.get_c1px32_k$(b);
      return compareValues(tmp, tmp$ret$1);
    };
  }
  function Metrics() {
  }
  protoOf(Metrics).auc_1axuw_k$ = function (score, y) {
    // Inline function 'kotlin.collections.sortedBy' call
    var this_0 = get_indices_0(score);
    // Inline function 'kotlin.comparisons.compareBy' call
    var tmp = Metrics$auc$lambda(score);
    var tmp$ret$0 = new sam$kotlin_Comparator$0_1(tmp);
    var idx = sortedWith(this_0, tmp$ret$0);
    var ranks = new Float64Array(score.get_size_woubt6_k$());
    var i = 0;
    while (i < idx.get_size_woubt6_k$()) {
      var j = i;
      while ((j + 1 | 0) < idx.get_size_woubt6_k$() && score.get_c1px32_k$(idx.get_c1px32_k$(j + 1 | 0)) === score.get_c1px32_k$(idx.get_c1px32_k$(i))) {
        j = j + 1 | 0;
      }
      var r = (i + j | 0) / 2.0 + 1;
      var inductionVariable = i;
      var last = j;
      if (inductionVariable <= last)
        do {
          var m = inductionVariable;
          inductionVariable = inductionVariable + 1 | 0;
          ranks[idx.get_c1px32_k$(m)] = r;
        }
         while (!(m === last));
      i = j + 1 | 0;
    }
    var tmp$ret$2;
    $l$block: {
      // Inline function 'kotlin.collections.count' call
      var tmp_0;
      if (isInterface(y, Collection)) {
        tmp_0 = y.isEmpty_y1axqb_k$();
      } else {
        tmp_0 = false;
      }
      if (tmp_0) {
        tmp$ret$2 = 0;
        break $l$block;
      }
      var count = 0;
      var _iterator__ex2g4s = y.iterator_jk1svi_k$();
      while (_iterator__ex2g4s.hasNext_bitz1p_k$()) {
        var element = _iterator__ex2g4s.next_20eer_k$();
        if (element) {
          count = count + 1 | 0;
          checkCountOverflow(count);
        }
      }
      tmp$ret$2 = count;
    }
    var pos = tmp$ret$2;
    var neg = y.get_size_woubt6_k$() - pos | 0;
    if (pos === 0 || neg === 0)
      return 0.5;
    var sum = 0.0;
    var inductionVariable_0 = 0;
    var last_0 = y.get_size_woubt6_k$() - 1 | 0;
    if (inductionVariable_0 <= last_0)
      do {
        var m_0 = inductionVariable_0;
        inductionVariable_0 = inductionVariable_0 + 1 | 0;
        if (y.get_c1px32_k$(m_0))
          sum = sum + ranks[m_0];
      }
       while (inductionVariable_0 <= last_0);
    return (sum - imul(pos, pos + 1 | 0) / 2.0) / (pos * neg);
  };
  protoOf(Metrics).accuracy_qzkcyv_k$ = function (pred, y) {
    var tmp0 = get_indices_0(pred);
    var tmp$ret$0;
    $l$block: {
      // Inline function 'kotlin.collections.count' call
      var tmp;
      if (isInterface(tmp0, Collection)) {
        tmp = tmp0.isEmpty_y1axqb_k$();
      } else {
        tmp = false;
      }
      if (tmp) {
        tmp$ret$0 = 0;
        break $l$block;
      }
      var count = 0;
      var inductionVariable = tmp0.first_1;
      var last = tmp0.last_1;
      if (inductionVariable <= last)
        do {
          var element = inductionVariable;
          inductionVariable = inductionVariable + 1 | 0;
          var it = element;
          if (pred.get_c1px32_k$(it) === y.get_c1px32_k$(it)) {
            count = count + 1 | 0;
            checkCountOverflow(count);
          }
        }
         while (!(element === last));
      tmp$ret$0 = count;
    }
    return tmp$ret$0 / y.get_size_woubt6_k$();
  };
  var Metrics_instance;
  function Metrics_getInstance() {
    return Metrics_instance;
  }
  function Rng(seed) {
    this.state_1 = seed;
  }
  protoOf(Rng).nextInt_ujorgc_k$ = function () {
    this.state_1 = this.state_1 + 1831565813 | 0;
    var t = this.state_1;
    t = imul(t ^ (t >>> 15 | 0), t | 1);
    t = (t + imul(t ^ (t >>> 7 | 0), t | 61) | 0) ^ t;
    return t ^ (t >>> 14 | 0);
  };
  protoOf(Rng).next_20eer_k$ = function () {
    return (this.nextInt_ujorgc_k$() >>> 1 | 0) / 2.147483648E9;
  };
  protoOf(Rng).uniform_vcdnrg_k$ = function (lo, hi) {
    return lo + (hi - lo) * this.next_20eer_k$();
  };
  protoOf(Rng).below_2tt9tl_k$ = function (n) {
    return coerceAtMost(numberToInt(this.next_20eer_k$() * n), n - 1 | 0);
  };
  protoOf(Rng).gauss_1mf8fv_k$ = function () {
    var u = 1.0 - this.next_20eer_k$();
    var tmp = -2.0;
    // Inline function 'kotlin.math.ln' call
    // Inline function 'kotlin.math.sqrt' call
    var x = tmp * Math.log(u);
    var tmp_0 = Math.sqrt(x);
    // Inline function 'kotlin.math.cos' call
    var x_0 = 2.0 * 3.141592653589793 * this.next_20eer_k$();
    return tmp_0 * Math.cos(x_0);
  };
  function Person(beta, benefit, cost, novelty, noveltyDays, learn, decay, weekend, noise, disruptP, stake, startDow) {
    this.beta_1 = beta;
    this.benefit_1 = benefit;
    this.cost_1 = cost;
    this.novelty_1 = novelty;
    this.noveltyDays_1 = noveltyDays;
    this.learn_1 = learn;
    this.decay_1 = decay;
    this.weekend_1 = weekend;
    this.noise_1 = noise;
    this.disruptP_1 = disruptP;
    this.stake_1 = stake;
    this.startDow_1 = startDow;
  }
  protoOf(Person).copy_o6cm7t_k$ = function (beta, benefit, cost, novelty, noveltyDays, learn, decay, weekend, noise, disruptP, stake, startDow) {
    return new Person(beta, benefit, cost, novelty, noveltyDays, learn, decay, weekend, noise, disruptP, stake, startDow);
  };
  protoOf(Person).copy$default_6s8l5d_k$ = function (beta, benefit, cost, novelty, noveltyDays, learn, decay, weekend, noise, disruptP, stake, startDow, $super) {
    beta = beta === VOID ? this.beta_1 : beta;
    benefit = benefit === VOID ? this.benefit_1 : benefit;
    cost = cost === VOID ? this.cost_1 : cost;
    novelty = novelty === VOID ? this.novelty_1 : novelty;
    noveltyDays = noveltyDays === VOID ? this.noveltyDays_1 : noveltyDays;
    learn = learn === VOID ? this.learn_1 : learn;
    decay = decay === VOID ? this.decay_1 : decay;
    weekend = weekend === VOID ? this.weekend_1 : weekend;
    noise = noise === VOID ? this.noise_1 : noise;
    disruptP = disruptP === VOID ? this.disruptP_1 : disruptP;
    stake = stake === VOID ? this.stake_1 : stake;
    startDow = startDow === VOID ? this.startDow_1 : startDow;
    return $super === VOID ? this.copy_o6cm7t_k$(beta, benefit, cost, novelty, noveltyDays, learn, decay, weekend, noise, disruptP, stake, startDow) : $super.copy_o6cm7t_k$.call(this, beta, benefit, cost, novelty, noveltyDays, learn, decay, weekend, noise, disruptP, stake, startDow);
  };
  protoOf(Person).toString = function () {
    return 'Person(beta=' + this.beta_1 + ', benefit=' + this.benefit_1 + ', cost=' + this.cost_1 + ', novelty=' + this.novelty_1 + ', noveltyDays=' + this.noveltyDays_1 + ', learn=' + this.learn_1 + ', decay=' + this.decay_1 + ', weekend=' + this.weekend_1 + ', noise=' + this.noise_1 + ', disruptP=' + this.disruptP_1 + ', stake=' + this.stake_1 + ', startDow=' + this.startDow_1 + ')';
  };
  protoOf(Person).hashCode = function () {
    var result = getNumberHashCode(this.beta_1);
    result = imul(result, 31) + getNumberHashCode(this.benefit_1) | 0;
    result = imul(result, 31) + getNumberHashCode(this.cost_1) | 0;
    result = imul(result, 31) + getNumberHashCode(this.novelty_1) | 0;
    result = imul(result, 31) + getNumberHashCode(this.noveltyDays_1) | 0;
    result = imul(result, 31) + getNumberHashCode(this.learn_1) | 0;
    result = imul(result, 31) + getNumberHashCode(this.decay_1) | 0;
    result = imul(result, 31) + getNumberHashCode(this.weekend_1) | 0;
    result = imul(result, 31) + getNumberHashCode(this.noise_1) | 0;
    result = imul(result, 31) + getNumberHashCode(this.disruptP_1) | 0;
    result = imul(result, 31) + getNumberHashCode(this.stake_1) | 0;
    result = imul(result, 31) + this.startDow_1 | 0;
    return result;
  };
  protoOf(Person).equals = function (other) {
    if (this === other)
      return true;
    if (!(other instanceof Person))
      return false;
    if (!equals(this.beta_1, other.beta_1))
      return false;
    if (!equals(this.benefit_1, other.benefit_1))
      return false;
    if (!equals(this.cost_1, other.cost_1))
      return false;
    if (!equals(this.novelty_1, other.novelty_1))
      return false;
    if (!equals(this.noveltyDays_1, other.noveltyDays_1))
      return false;
    if (!equals(this.learn_1, other.learn_1))
      return false;
    if (!equals(this.decay_1, other.decay_1))
      return false;
    if (!equals(this.weekend_1, other.weekend_1))
      return false;
    if (!equals(this.noise_1, other.noise_1))
      return false;
    if (!equals(this.disruptP_1, other.disruptP_1))
      return false;
    if (!equals(this.stake_1, other.stake_1))
      return false;
    if (!(this.startDow_1 === other.startDow_1))
      return false;
    return true;
  };
  function Life(person, did, strength, cost) {
    this.person_1 = person;
    this.did_1 = did;
    this.strength_1 = strength;
    this.cost_1 = cost;
  }
  protoOf(Life).get_stuck_iyqbn7_k$ = function () {
    return Sim_instance.stuck_mh5dfc_k$(this.did_1);
  };
  function Companion_7() {
    Companion_instance_7 = this;
    this.STANDARD_1 = new World('standard', rangeTo(8.0, 35.0), rangeTo(0.005, 0.03), 0.25);
    this.HARDER_1 = new World('harder', rangeTo(4.0, 15.0), rangeTo(0.02, 0.06), 0.25);
  }
  var Companion_instance_7;
  function Companion_getInstance_7() {
    if (Companion_instance_7 == null)
      new Companion_7();
    return Companion_instance_7;
  }
  function World(name, noveltyDays, disrupt, pledgeShare) {
    Companion_getInstance_7();
    this.name_1 = name;
    this.noveltyDays_1 = noveltyDays;
    this.disrupt_1 = disrupt;
    this.pledgeShare_1 = pledgeShare;
  }
  function Sim() {
    this.DAYS_1 = 70;
    this.LABEL_FROM_1 = 63;
    this.LABEL_MIN_1 = 5;
  }
  protoOf(Sim).stuck_mh5dfc_k$ = function (did) {
    var tmp0 = until(63, 70);
    var tmp$ret$0;
    $l$block: {
      // Inline function 'kotlin.collections.count' call
      var tmp;
      if (isInterface(tmp0, Collection)) {
        tmp = tmp0.isEmpty_y1axqb_k$();
      } else {
        tmp = false;
      }
      if (tmp) {
        tmp$ret$0 = 0;
        break $l$block;
      }
      var count = 0;
      var inductionVariable = tmp0.first_1;
      var last = tmp0.last_1;
      if (inductionVariable <= last)
        do {
          var element = inductionVariable;
          inductionVariable = inductionVariable + 1 | 0;
          if (did[element]) {
            count = count + 1 | 0;
            checkCountOverflow(count);
          }
        }
         while (!(element === last));
      tmp$ret$0 = count;
    }
    return tmp$ret$0 >= 5;
  };
  protoOf(Sim).person_srtx02_k$ = function (rng, world) {
    var pledged = rng.next_20eer_k$() < world.pledgeShare_1;
    var tmp = rng.uniform_vcdnrg_k$(0.3, 1.0);
    // Inline function 'kotlin.math.exp' call
    var x = 0.3 * rng.gauss_1mf8fv_k$();
    var tmp_0 = 0.6 * Math.exp(x);
    // Inline function 'kotlin.math.exp' call
    var x_0 = 0.3 * rng.gauss_1mf8fv_k$();
    var tmp$ret$1 = Math.exp(x_0);
    return new Person(tmp, tmp_0, tmp$ret$1, rng.uniform_vcdnrg_k$(0.4, 1.4), rng.uniform_vcdnrg_k$(world.noveltyDays_1.get_start_iypx6h_k$(), world.noveltyDays_1.get_endInclusive_r07xpi_k$()), rng.uniform_vcdnrg_k$(0.03, 0.1), rng.uniform_vcdnrg_k$(0.02, 0.1), rng.uniform_vcdnrg_k$(0.7, 1.8), rng.uniform_vcdnrg_k$(0.2, 0.6), rng.uniform_vcdnrg_k$(world.disrupt_1.get_start_iypx6h_k$(), world.disrupt_1.get_endInclusive_r07xpi_k$()), pledged ? rng.uniform_vcdnrg_k$(0.1, 0.4) : 0.0, rng.below_2tt9tl_k$(7));
  };
  protoOf(Sim).person$default_lp1utb_k$ = function (rng, world, $super) {
    world = world === VOID ? Companion_getInstance_7().STANDARD_1 : world;
    return $super === VOID ? this.person_srtx02_k$(rng, world) : $super.person_srtx02_k$.call(this, rng, world);
  };
  protoOf(Sim).live_g6x0ey_k$ = function (p, rng) {
    var did = booleanArray(70);
    var strength = new Float64Array(70);
    var costs = new Float64Array(70);
    var h = 0.0;
    var disrupted = 0;
    var benefit = p.benefit_1;
    var inductionVariable = 0;
    if (inductionVariable < 70)
      do {
        var t = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        var dow = (p.startDow_1 + t | 0) % 7 | 0;
        var startsBadPatch = rng.next_20eer_k$() < p.disruptP_1;
        var patchLength = 2 + rng.below_2tt9tl_k$(5) | 0;
        // Inline function 'kotlin.math.exp' call
        var x = p.noise_1 * rng.gauss_1mf8fv_k$();
        var shock = Math.exp(x);
        var tmp = benefit;
        // Inline function 'kotlin.math.exp' call
        var x_0 = 0.06 * rng.gauss_1mf8fv_k$();
        benefit = tmp * Math.exp(x_0);
        if (disrupted > 0) {
          disrupted = disrupted - 1 | 0;
        } else if (startsBadPatch)
          disrupted = patchLength;
        var cost = p.cost_1 * (1 - 0.75 * h) * shock;
        if (dow >= 5)
          cost = cost * p.weekend_1;
        if (disrupted > 0)
          cost = cost * 2.2;
        var tmp_0 = p.beta_1 * benefit;
        // Inline function 'kotlin.math.exp' call
        var x_1 = (-t | 0) / p.noveltyDays_1;
        var tmp$ret$2 = Math.exp(x_1);
        var worth = tmp_0 + p.novelty_1 * tmp$ret$2 + p.stake_1;
        did[t] = worth > cost;
        h = did[t] ? h + p.learn_1 * (1 - h) : h * (1 - p.decay_1);
        strength[t] = h;
        costs[t] = cost;
      }
       while (inductionVariable < 70);
    return new Life(p, did, strength, costs);
  };
  protoOf(Sim).population_7zpbaw_k$ = function (n, seed, world) {
    // Inline function 'kotlin.collections.map' call
    var this_0 = until(0, n);
    // Inline function 'kotlin.collections.mapTo' call
    var destination = ArrayList_init_$Create$_0(collectionSizeOrDefault(this_0, 10));
    var inductionVariable = this_0.first_1;
    var last = this_0.last_1;
    if (inductionVariable <= last)
      do {
        var item = inductionVariable;
        inductionVariable = inductionVariable + 1 | 0;
        var i = item;
        var rng = new Rng(imul(seed, 1000003) + i | 0);
        var tmp$ret$0 = Sim_instance.live_g6x0ey_k$(Sim_instance.person_srtx02_k$(rng, world), rng);
        destination.add_utx5q5_k$(tmp$ret$0);
      }
       while (!(item === last));
    return destination;
  };
  protoOf(Sim).population$default_l3k26h_k$ = function (n, seed, world, $super) {
    world = world === VOID ? Companion_getInstance_7().STANDARD_1 : world;
    return $super === VOID ? this.population_7zpbaw_k$(n, seed, world) : $super.population_7zpbaw_k$.call(this, n, seed, world);
  };
  var Sim_instance;
  function Sim_getInstance() {
    return Sim_instance;
  }
  function TrainedModel() {
    TrainedModel_instance = this;
    var tmp = this;
    // Inline function 'kotlin.intArrayOf' call
    tmp.CHECKPOINTS_1 = new Int32Array([7, 14, 21, 28]);
    var tmp_0 = this;
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp_1 = new Float64Array([0.6130892857142827, 0.6130892857142827, 0.0, 0.37355357142857476, 0.5163571428571526, 1.518625, 0.11816249999999923, 0.248875]);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp_2 = new Float64Array([0.33706657306995214, 0.33706657306995214, 1.0, 0.4148531516527677, 0.35025908049527393, 2.00010077480477, 0.36331649232279156, 0.4323612313505668]);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp$ret$3 = new Float64Array([0.720046255219288, 0.720046255219288, 0.0, 0.25037104895130113, -0.11699783691085822, 0.1313640504020839, -0.05585124480670143, 0.45560735785209844]);
    var tmp_3 = new LogisticModel(tmp_1, tmp_2, tmp$ret$3, -0.8563472580996886);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp_4 = new Float64Array([0.5928125000000017, 0.5725357142857118, -0.04055357142857143, 0.5878571428571475, 0.8647857142857223, 1.8461875, 0.1091999999999991, 0.248875]);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp_5 = new Float64Array([0.33703576998875723, 0.3738162251067523, 0.22876286556326772, 0.7743697239612157, 0.6853479341300591, 2.1594554787824376, 0.2741835334224129, 0.4323612313505668]);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp$ret$6 = new Float64Array([0.9275969896182907, 0.824919048590363, -0.037289626199617704, 0.2516218294932828, -0.06841038109852428, 0.07686047547155901, -0.05957542577282069, 0.4164277570292348]);
    var tmp_6 = new LogisticModel(tmp_4, tmp_5, tmp$ret$6, -1.005787284684999);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp_7 = new Float64Array([0.5755119047618974, 0.5409107142857135, -0.07217857142857204, 0.7800892857142873, 1.1580178571428539, 2.0680833333333313, 0.09970833333333337, 0.248875]);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp_8 = new Float64Array([0.3448450864447977, 0.3974469380416462, 0.2594921428364937, 1.119100856367269, 1.021249859334763, 2.2759682173503695, 0.2332426572322841, 0.4323612313505668]);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp$ret$9 = new Float64Array([1.160406691480615, 0.17000570718719069, 0.23979128065070038, 0.491427199663491, -0.07172432706472491, -0.3508892046341931, -0.023469971004416768, 0.402336565359749]);
    var tmp_9 = new LogisticModel(tmp_7, tmp_8, tmp$ret$9, -1.1070187004472116);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp_10 = new Float64Array([0.5593660714285731, 0.5109285714285712, -0.10216071428571469, 0.9572321428571423, 1.4292499999999804, 2.25321875, 0.09227812500000036, 0.248875]);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp_11 = new Float64Array([0.3522385137709238, 0.41356828890987435, 0.2895182921990595, 1.4620034451603925, 1.3578361194547346, 2.368253038032154, 0.20811313214567428, 0.4323612313505668]);
    // Inline function 'kotlin.doubleArrayOf' call
    var tmp$ret$12 = new Float64Array([0.5501890385579835, 0.6668201009246152, 0.24758964287174515, 0.45580225324706514, 0.13308930375469802, -0.553845089608944, -0.011708364375370962, 0.374875001062059]);
    tmp_0.MODELS_1 = listOf_0([tmp_3, tmp_6, tmp_9, new LogisticModel(tmp_10, tmp_11, tmp$ret$12, -1.2008694779683255)]);
  }
  var TrainedModel_instance;
  function TrainedModel_getInstance() {
    if (TrainedModel_instance == null)
      new TrainedModel();
    return TrainedModel_instance;
  }
  function predict(history, startDow, committed) {
    return Api_instance.predict_mfa05q_k$(history, startDow, committed);
  }
  function simulate(beta, stake, seed) {
    return Api_instance.simulate_64ejv0_k$(beta, stake, seed);
  }
  function cohort(stake, n, seed) {
    return Api_instance.cohort_7xuuq7_k$(stake, n, seed);
  }
  function trainAgain(n, seed) {
    return Api_instance.trainAgain_3c8ke0_k$(n, seed);
  }
  function modelInfo() {
    return Api_instance.modelInfo_x99zex_k$();
  }
  //region block: post-declaration
  protoOf(InternalHashMap).containsAllEntries_m9iqdx_k$ = containsAllEntries;
  //endregion
  //region block: init
  Unit_instance = new Unit();
  _stableSortingIsSupported = null;
  Companion_instance_1 = new Companion_1();
  Companion_instance_2 = new Companion_2();
  Companion_instance_3 = new Companion_3();
  Companion_instance_4 = new Companion_4();
  EmptyIterator_instance = new EmptyIterator();
  Companion_instance_6 = new Companion_6();
  Api_instance = new Api();
  Json_instance = new Json();
  Logistic_instance = new Logistic();
  Metrics_instance = new Metrics();
  Sim_instance = new Sim();
  //endregion
  //region block: exports
  function $jsExportAll$(_) {
    _.predict = predict;
    _.simulate = simulate;
    _.cohort = cohort;
    _.trainAgain = trainAgain;
    _.modelInfo = modelInfo;
  }
  $jsExportAll$(_);
  //endregion
  return _;
}(typeof resolution === 'undefined' ? {} : resolution);
