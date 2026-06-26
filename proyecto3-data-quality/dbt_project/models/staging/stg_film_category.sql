select
    fc.film_id,
    c.category_id,
    trim(c.name) as category_name

from raw.film_category fc
inner join raw.category c
    on fc.category_id = c.category_id
