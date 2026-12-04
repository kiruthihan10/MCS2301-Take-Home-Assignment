# A nested call sees the caller's parameter only with dynamic scoping.
# expect static: 3
# expect dynamic: 12
let x = 1 in
let fun add_x(n) = n + x in
let fun invoke(x) = add_x(2) in
invoke(10)
