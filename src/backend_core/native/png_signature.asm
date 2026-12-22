; System V AMD64: rdi = buffer, rsi = length; eax = 0 or 1.
global stylist_is_png
section .text
stylist_is_png:
    xor eax, eax
    test rdi, rdi
    jz .done
    cmp rsi, 8
    jb .done
    mov rdx, 0x0a1a0a0d474e5089
    cmp qword [rdi], rdx
    sete al
.done:
    ret
section .note.GNU-stack noalloc noexec nowrite progbits
