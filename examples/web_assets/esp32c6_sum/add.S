/* Deliberately uses the RV32I ADD instruction through the C ABI. */
.text
.align 2
.global asset_add
.type asset_add, @function
asset_add:
    add a0, a0, a1
    ret
.size asset_add, .-asset_add
