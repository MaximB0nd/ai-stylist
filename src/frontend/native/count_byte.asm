; System V AMD64: rdi=buffer, rsi=length, dl=value; rax=match count.
global frontend_count_byte
section .text
frontend_count_byte:
    xor eax, eax
    test rsi, rsi
    jz .done
    xor ecx, ecx
.next:
    cmp byte [rdi + rcx], dl
    jne .advance
    inc rax
.advance:
    inc rcx
    cmp rcx, rsi
    jb .next
.done:
    ret
section .note.GNU-stack noalloc noexec nowrite progbits
