const wholeNumber = new Intl.NumberFormat('en-US')
const compactDollars = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  notation: 'compact',
  maximumFractionDigits: 1,
})

export const count = (value: number) => wholeNumber.format(value)
export const usd = (value: number) => `$${wholeNumber.format(value)}`
export const usdShort = (value: number) => compactDollars.format(value)

/** The currency code, not a symbol: "$" alone could be US, Canadian, Australian or Singapore. */
export const local = (value: number, currency: string) => `${currency} ${wholeNumber.format(value)}`
