// Sync api-reference/openapi.yaml from the Partner API source code (the source of truth).
//
// 1. In the API repo (../empanda-partner-api), with its Node version and dependencies installed:
//      npm run generate:openapi        # writes openapi.yaml to that repo's root (git-ignored)
// 2. From this repo's root:
//      JS_YAML=../empanda-partner-api/node_modules/js-yaml \
//        node scripts/sync-openapi.cjs ../empanda-partner-api/openapi.yaml api-reference/openapi.yaml
//
// The generated spec is used as-is, except that only the sandbox server is kept,
// and version labels and internal backend details are removed from titles and descriptions.
// The V1 quote and purchase endpoints are not published: the API already hides them from its spec.
// Which endpoints appear in the docs is controlled by the explicit endpoint lists in docs.json.
const fs = require("fs");
const yaml = require(require("path").resolve(process.env.JS_YAML));
const [generated, out] = process.argv.slice(2);

const spec = yaml.load(fs.readFileSync(generated, "utf8"));
// The endpoint pages and the Try it playground only offer sandbox, so readers never send test
// requests to production. The production URL is given in the introduction guide.
const PUBLIC_SERVERS = ["https://partnerapi.fayehq.com"];
spec.servers = (spec.servers || []).filter((s) => PUBLIC_SERVERS.includes(s.url));
// The docs call the non-production environment "Sandbox".
const SERVER_NAMES = { "https://partnerapi.fayehq.com": "Sandbox" };
for (const s of spec.servers) s.description = SERVER_NAMES[s.url];

const v1Legacy = ["/v1/quote", "/v1/quote/recalculate", "/v1/purchase"].filter((p) => spec.paths[p]);
if (v1Legacy.length) {
  console.error("Unexpected V1 legacy paths in the generated spec:", v1Legacy.join(", "));
  process.exit(1);
}

// Get policy: the API serves /v1/policy/code/{policyCode}/email and, for older integrations,
// /v1/policy/code/{policyCode}/email/{email}, ignoring the email value. The docs document only the
// form without the email value. The generated spec also declares the email path parameter on that
// form, which isn't in its URL, so it's removed.
const GET_POLICY = "/v1/policy/code/{policyCode}/email";
if (!spec.paths[GET_POLICY]?.get) {
  console.error("Missing operation: get", GET_POLICY);
  process.exit(1);
}
delete spec.paths[`${GET_POLICY}/{email}`];
spec.paths[GET_POLICY].get.parameters = spec.paths[GET_POLICY].get.parameters.filter((p) => !(p.in === "path" && p.name === "email"));

// Presentation only: the docs treat the current flow as the only integration, so version labels
// ("V2") are removed from titles, tags, descriptions, and schema names. Paths (/v2/...) are real
// URLs and stay unchanged. Internal backend details are removed from descriptions.
const TAG_RENAMES = { "Quote & Save V2": "Quote" };
const DESCRIPTION_FIXES = [
  [/ using the V2 API endpoint/g, ""],
  [/\s*This endpoint calls the backend \S+ endpoint\./g, ""],
  [/^Saves and pays for a policy\..*$/s, "Pays for protection and issues the policy."],
  [/ \(V2 format\)/g, ""],
  [/^First day of trip$/, "First day of trip."],
  [/^Final day of trip$/, "Last day of trip."],
  [/^Date of birth$/, "Date of birth."],
  [/^Email address$/, "Email address."],
  [/^The number of travellers$/, "The number of travellers."],
  [/^List of travellers$/, "List of travellers."],
  [/^Payment service - required field$/, "Your payment provider: `checkOut` for Checkout.com or `stripe` for Stripe. Use the value Faye set up for your account."],
  [/^Country code \(ISO 3166-1 alpha-2\)$/, "Country code (ISO 3166-1 alpha-2)."],
  [/^Value of non-refundable trip costs in \$USD\. Minimum \$1000\. Maximum is \$150,000 or \$50,000 per traveler \(the lower between them\)$/,
    "Value of non-refundable trip costs in USD, as a whole number."],
  [/^Returns a purchased policy if exists\. In case the policy was reissued .*$/s,
    "Returns a purchased policy. When a policy is modified, both the actual policy and older versions are returned."],
  [/^Generates a price quote based on specified amendment$/,
    "Returns the price difference for a policy when trip cost or dates change.\n\n<Note>The response returns a `changeKey`. It expires after one hour: `expiration` gives the expiry time as a Unix timestamp in milliseconds.</Note>"],
  [/^Applies the specified amendment changes to the policy$/,
    "Updates the coverage terms issuing a new policy.\n\n<Note>The payment token (`token`) is required on every request, even when the price doesn't change.</Note>"],
  [/^Cancels an existing policy$/, "Cancels an active policy."],
  [/^Generates price quotes for multiple products\.$/, "Create a quote for applicable insurance products."],
  [/^Retrieves all quotes in a multi-quote group using the group hash\.$/, "Returns all the quotes in a group."],
  [/^Retrieves a specific quote from a multi-quote group using the group hash and quote hashcode\.$/, "Returns a single quote from a group."],
  [/^Relevant only for specific partners\. This endpoint lists all the available insurance products$/, "Returns all the available protection products."],
  [/^Relevant only for specific partners\. This endpoint lists all the available insurance products based on destination and state of residency$/,
    "Returns all the available protection products, filtered by destination or the traveller's state of residence."],
  [/^Recalculates the quote prices after making changes\.$/, "Returns new insurance quotes when trip cost, dates, travellers, or add-ons change."],
  // Currency reads "USD", not "$USD".
  [/\$USD\b/g, "USD"],
  [/^Whether the traveller is a driver$/, "Whether the traveller is a driver."],
  [/^Whether this is the main traveller$/, "Whether this is the main traveller. Set it to `true` for one traveller."],
  [/^A unique identifier for the agent triggering this quote$/, "A UUID for the agent requesting the quote."],
  // residency is hidden, so residence's description doesn't refer to it.
  [/^Residence information \(backward compatibility - accepts string\)\..*$/s,
    "Main traveller's state of residence, as a 2-letter US state code, such as `CA`, or the full state name."],
  // The placeholder traveller flag is hidden from the docs, so the names don't refer to it.
  [/^(First|Last) name\. Required for real travellers; omit when isPlaceHolderTraveller is true\.$/, "$1 name."],
  // The docs spell traveller with a double l, like the API's field names.
  [/\b([Tt])raveler(?=s?\b)/g, "$1raveller"],
];

const schemas = spec.components?.schemas || {};
const schemaRenames = {};
for (const name of Object.keys(schemas)) {
  const plain = name.replace(/V2$/, "");
  if (plain !== name && !schemas[plain]) schemaRenames[name] = plain;
}
for (const [from, to] of Object.entries(schemaRenames)) {
  schemas[to] = schemas[from];
  delete schemas[from];
}

const walk = (node) => {
  if (Array.isArray(node)) return node.forEach(walk);
  if (!node || typeof node !== "object") return;
  for (const [key, value] of Object.entries(node)) {
    if (key === "$ref" && typeof value === "string") {
      const name = value.split("/").pop();
      if (schemaRenames[name]) node[key] = value.replace(/[^/]+$/, schemaRenames[name]);
    } else if (key === "description" && typeof value === "string") {
      node[key] = DESCRIPTION_FIXES.reduce((text, [pattern, replacement]) => text.replace(pattern, replacement), value).trim();
    } else if (key === "summary" && typeof value === "string") {
      node[key] = value.replace(/\s*\(V2\)/g, "");
    } else if (key === "tags" && Array.isArray(value) && value.every((t) => typeof t === "string")) {
      node[key] = value.map((t) => TAG_RENAMES[t] || t);
    } else {
      walk(value);
    }
  }
};
walk(spec.paths);
walk(spec.components);

// Endpoint titles in the docs sidebar and pages, where the API's own summary reads poorly.
const SUMMARY_RENAMES = {
  "post /v2/quote/multi": "Get quote",
  "get /v2/quote/multi/{groupHash}": "Get quote group",
  "get /v2/quote/multi/{groupHash}/{hashcode}": "Get quote from group",
  "post /v2/quote/recalculate": "Requote",
  "post /v2/purchase": "Purchase policy",
  "get /v1/policy/code/{policyCode}/email": "Get policy",
  "post /v1/amendment": "Quote policy update",
  "post /v1/amendment/apply/changes": "Update policy",
  "delete /v1/amendment/cancel": "Cancel policy",
};
for (const [key, summary] of Object.entries(SUMMARY_RENAMES)) {
  const [method, path] = key.split(" ");
  const operation = spec.paths[path]?.[method];
  if (!operation) {
    console.error(`Missing operation for summary rename: ${key}`);
    process.exit(1);
  }
  operation.summary = summary;
}

// Fail if any version label is still visible to readers.
const visible = [];
const scan = (node, trail) => {
  if (Array.isArray(node)) return node.forEach((n, i) => scan(n, `${trail}[${i}]`));
  if (!node || typeof node !== "object") return;
  for (const [key, value] of Object.entries(node)) {
    if (["description", "summary", "title"].includes(key) && typeof value === "string" && /\bV2\b/.test(value)) visible.push(`${trail}.${key}`);
    else if (key === "tags" && Array.isArray(value) && value.some((t) => typeof t === "string" && /V2/.test(t))) visible.push(`${trail}.tags`);
    else scan(value, `${trail}.${key}`);
  }
};
// Responses: the API's Swagger decorators declare 401 and 402 and some wrong success codes.
// Replace every documented endpoint's responses with what the code actually returns
// (check ../empanda-partner-api before you change a status or message).
spec.components = spec.components || {};
spec.components.schemas = spec.components.schemas || {};
// Error fields, one copy per status code so statusCode names its own code ("HTTP status code, 403.").
// Inline rather than a shared $ref for that reason. Order matches what the API returns: message, error,
// statusCode. No object description: Mintlify shows it unstyled above the fields.
// Responses with one fixed message state it as the message's description (403: `Forbidden resource`).
const FIXED_MESSAGES = { 403: "Forbidden resource" };
// The error field's value for codes whose responses always include it.
const STATUS_NAMES = { 400: "Bad Request", 403: "Forbidden" };
const errorSchema = (code) => ({
  type: "object",
  properties: {
    message: FIXED_MESSAGES[code]
      ? { type: "string", description: `\`${FIXED_MESSAGES[code]}\`` }
      : {
          // A string, or a list of strings when several fields fail validation. A oneOf would show a type
          // menu, so the type is described instead.
          description: "What went wrong. A list of messages when several fields fail validation.",
        },
    error: {
      type: "string",
      description: STATUS_NAMES[code] ? `HTTP status, ${STATUS_NAMES[code]}.` : "Name of the HTTP status. Not every error includes it.",
    },
    statusCode: { type: "number", description: `HTTP status code, ${code}.` },
  },
});
// Same key order as the error fields, so the example panel matches the field list.
const err = (statusCode, message, error) => ({ message, ...(error ? { error } : {}), statusCode });
// The error field is only listed when one of the examples includes it: NestJS leaves it out of
// errors thrown with a plain message (Policy not found, Trip already started, Internal server error).
const schemaFor = (examples) => {
  const schema = errorSchema(examples.find(([, v]) => v.statusCode)?.[1].statusCode ?? examples[0][1].statusCode);
  if (!examples.some(([, v]) => "error" in v)) delete schema.properties.error;
  return schema;
};
const res = (description, examples) => ({
  description,
  content: {
    "application/json": {
      schema: schemaFor(examples),
      ...(examples.length === 1
        ? { example: examples[0][1] }
        : { examples: Object.fromEntries(examples.map(([summary, value]) => [summary.toLowerCase().replace(/\W+/g, "-"), { summary, value }])) }),
    },
  },
});
const R403 = res("The bearer token is missing, invalid, or inactive, or your account can't use this endpoint.", [["Forbidden", err(403, "Forbidden resource", "Forbidden")]]);
const R404_POLICY = res("No policy matches the policy code.", [["Policy not found", err(404, "Policy not found")]]);
const TRIP_ERRORS = [["Trip already started", err(400, "Trip already started")], ["Trip already ended", err(400, "Trip already ended")]];
const R400_TRIP = res("You can't update a policy once the trip has started or ended.", TRIP_ERRORS);
// Cancel policy also returns 400 when Faye's cancellation checks fail. That body has an errors list
// and no statusCode (amendment.service.ts, cancelPolicy).
const R400_CANCEL = res("You can't cancel a policy once the trip has started or ended. `Unable to cancel policy` means Faye couldn't cancel the policy: the `errors` array explains why.", [
  ...TRIP_ERRORS,
  ["Unable to cancel policy", { message: "Unable to cancel policy", errors: ["Reason the policy can't be cancelled"] }],
]);
R400_CANCEL.content["application/json"].schema.properties.errors = {
  type: "array",
  items: { type: "string" },
  description: "Why Faye couldn't cancel the policy. Only in `Unable to cancel policy` responses.",
};
const RESPONSES = {
  // Every pricing service failure, including timeouts, comes back as 400 (empanda-multi-quote-client.service.ts).
  "post /v2/quote/multi": { 400: res("The request failed validation or a trip or product rule, or Faye couldn't create the quote. `An error happened when creating the multi-quote` means Faye's pricing service didn't answer, for example after a timeout: retry with exponential backoff.", [
    ["Validation", err(400, ["Departure date must be a valid date in the format yyyy-mm-dd"], "Bad Request")],
    ["Rule", err(400, "Departure date must be before return date.", "Bad Request")],
    ["No answer", err(400, "An error happened when creating the multi-quote", "Bad Request")],
  ]), 403: R403 },
  "get /v2/quote/multi/{groupHash}": { 400: res("No quotes match the group hash.", [["Unknown group hash", err(400, "No quotes found for the given group hash", "Bad Request")]]), 403: R403 },
  "get /v2/quote/multi/{groupHash}/{hashcode}": { 400: res("The quote couldn't be retrieved.", [["Not retrieved", err(400, "An error happened when getting the quote from multi-quote", "Bad Request")]]), 403: R403 },
  "post /v2/quote/recalculate": { 400: res("The request failed validation or a trip or product rule, or Faye couldn't recalculate the quote. `An error happened when recalculating the quote` means Faye's pricing service didn't answer, for example after a timeout: retry with exponential backoff.", [
    ["Validation", err(400, ["Cannot provide addons property. Please provide coverageOptions."], "Bad Request")],
    ["No answer", err(400, "An error happened when recalculating the quote", "Bad Request")],
  ]), 403: R403 },
  "post /v2/purchase": {
    // A declined payment's message is the backend's reason, passed through unchanged; the example is a
    // placeholder. With no answer from the backend, the API sends its own message
    // (empanda-quote-client.service.ts, saveAndPayV2).
    400: res("The request failed validation, or the payment was declined. When the payment is declined, `message` gives the payment service's reason. `An error happened when saving and paying for the quote` means Faye got no answer while charging: the purchase may have gone through, so don't retry automatically.", [
      ["Payment declined", err(400, "The payment service's reason for declining the charge", "Bad Request")],
      ["No answer while charging", err(400, "An error happened when saving and paying for the quote", "Bad Request")],
      ["Validation", err(400, ["property cardNumber should not exist"], "Bad Request")],
    ]),
    403: R403,
    500: res("Something went wrong while processing. The payment may have gone through: don't retry automatically.", [["Server error", err(500, "Internal server error")]]),
  },
  "get /v1/product": { 403: R403 },
  "get /v1/quote/products": { 403: R403 },
  "get /v1/policy/code/{policyCode}/email": { 403: R403, 404: R404_POLICY },
  "post /v1/amendment": { 400: R400_TRIP, 403: R403 },
  "post /v1/amendment/apply/changes": { 400: R400_TRIP, 403: R403, 404: R404_POLICY },
  "delete /v1/amendment/cancel": { 400: R400_CANCEL, 403: R403, 404: R404_POLICY },
};
// Fields partners don't use are hidden, and the names sit together. Property order is
// the order the docs and request samples show.
const DOCS_HIDDEN = {
  TravellerDto: ["profileImage", "isPlaceHolderTraveller"],
  // advisorId: partners don't send it in quote requests.
  CreateMultiQuoteDto: ["timezone", "utms", "residency", "coverageOptions", "advisorId"],
  PlaceDetailsDto: ["areaLevel1", "locality", "label", "googleId", "fullCountryName"],
  SaveAndPayDto: ["osInfoDto"],
  // Requote: partners change a purchased policy with the amendment endpoints, not this flag.
  RecalculateQuoteDto: ["isAmendment"],
  // Purchase policy fills plans only when the backend still sends savedPoliciesInfos, which it no longer does.
  PurchasePolicyDto: ["plans"],
  // Partners only send the payment provider and its card token.
  PaymentInfoDto: [
    "quoteId", "paymentIntent", "paymentMethod", "customer", "paymentIp", "paymentMethodNonce",
    "useVoucher", "purchasePaymentType", "validateIntentAmount", "companyId",
  ],
};
for (const [name, fields] of Object.entries(DOCS_HIDDEN)) {
  const schema = schemas[name];
  for (const field of fields) {
    if (!schema || !schema.properties || !schema.properties[field]) {
      console.error(`Missing property to hide: ${name}.${field}`);
      process.exit(1);
    }
    delete schema.properties[field];
    if (schema.required) schema.required = schema.required.filter((f) => f !== field);
    if (schema.required && !schema.required.length) delete schema.required;
  }
}
// Examples that match what the description promises. Trip dates sit in the future (2027), because the
// playground prefills them and trips can't start in the past. The initial deposit date sits in the past,
// because it can't be in the future.
const EXAMPLES = {
  // Get quote dates must be yyyy-mm-dd exactly (create-multi-quote-V2.dto.ts), so no time part.
  CreateMultiQuoteDto: {
    departureDate: "2027-11-30",
    returnDate: "2027-12-30",
    tripCost: 1000,
  },
  RecalculateQuoteDto: { tripStartDate: "2027-06-15T00:00:00.000Z", tripEndDate: "2027-06-30T00:00:00.000Z" },
  CarDateDto: { startDate: "2027-05-18T00:00:00.000Z", endDate: "2027-05-19T00:00:00.000Z" },
  InitialDepositBaseCoverageOptionRequestDto: { initialDepositDate: "2026-12-15T00:00:00.000Z" },
};
for (const [name, fields] of Object.entries(EXAMPLES)) {
  for (const [field, example] of Object.entries(fields)) {
    const prop = schemas[name] && schemas[name].properties && schemas[name].properties[field];
    if (!prop) {
      console.error(`Missing property for example: ${name}.${field}`);
      process.exit(1);
    }
    prop.example = example;
  }
}
// Ahead of the API: the docs show these fields before the API accepts them (context, tripType,
// travellers[].state, travellers[].country). A product decision.
// Until the API ships them, requests built from the docs fail (no residency) or lose data
// (numberOfTravellers and context are ignored). Remove each entry once the generated spec has the field.
// Get quote and Requote share the context object. Inline, not a $ref: Mintlify renders a referenced
// object (allOf) with a narrower layout.
const CONTEXT = {
  type: "object",
  description: "Your own references for the quote.",
  properties: {
    userId: {
      type: "string",
      description: "A UUID for your user who requests the quote.",
      example: "730194826551",
    },
    orderId: {
      type: "string",
      description: "Your order or booking ID.",
      example: "ORD-20270815-4821",
    },
  },
};
const DOCS_ADDED = {
  RecalculateQuoteDto: { context: CONTEXT },
  CreateMultiQuoteDto: {
    context: CONTEXT,
    tripType: {
      type: "string",
      default: "roundTrip",
      // Options are listed in the description, so they read before the multiCity rule.
      description:
        "Type of trip. Options are: `roundTrip`, `oneWay`, `multiCity`. For `multiCity`, send two or more countries in `destination`. Defaults to `roundTrip`.",
    },
  },
  TravellerDto: {
    country: {
      type: "string",
      description: "Country of residence.",
      example: "US",
    },
    state: {
      type: "string",
      description: "State of residence, as a 2-letter US state code or the full state name.",
      example: "CA",
    },
  },
};
for (const [name, fields] of Object.entries(DOCS_ADDED)) {
  for (const [field, def] of Object.entries(fields)) {
    if (schemas[name].properties[field]) {
      console.error(`${name}.${field} now comes from the API: remove it from DOCS_ADDED`);
      process.exit(1);
    }
    schemas[name].properties[field] = def;
  }
}
const DOCS_RENAMED = { CreateMultiQuoteDto: { noTravellers: "numberOfTravellers" } };
for (const [name, renames] of Object.entries(DOCS_RENAMED)) {
  const props = schemas[name].properties;
  for (const [from, to] of Object.entries(renames)) {
    if (!props[from]) {
      console.error(`Missing property to rename: ${name}.${from}`);
      process.exit(1);
    }
    const renamed = {};
    for (const key of Object.keys(props)) renamed[key === from ? to : key] = props[key];
    schemas[name].properties = renamed;
    if (schemas[name].required) schemas[name].required = schemas[name].required.map((f) => (f === from ? to : f));
  }
}
// Ahead of the API: defaults the docs promise for fields the API doesn't apply yet (it ignores
// numberOfTravellers and has no default for noTravellers). A product decision.
const DOCS_DEFAULTS = { CreateMultiQuoteDto: { numberOfTravellers: 2 } };
for (const [name, fields] of Object.entries(DOCS_DEFAULTS)) {
  for (const [field, value] of Object.entries(fields)) {
    const prop = schemas[name].properties[field];
    if (!prop) {
      console.error(`Missing property for default: ${name}.${field}`);
      process.exit(1);
    }
    if ("default" in prop) {
      console.error(`${name}.${field} now has a default from the API: remove it from DOCS_DEFAULTS`);
      process.exit(1);
    }
    prop.default = value;
    prop.description = `${prop.description} Defaults to \`${value}\`.`;
  }
}
// Fields the docs show as required although the API accepts requests without them. A product decision:
// partners should always send them. This deliberately departs from the code, which marks them @IsOptional
// or doesn't have them yet (DOCS_ADDED fields, so this runs after those are added).
const DOCS_REQUIRED = { CreateMultiQuoteDto: ["tripCost", "residence"], TravellerDto: ["state", "country", "mainTraveller"], PaymentInfoDto: ["paymentToken"] };
for (const [name, fields] of Object.entries(DOCS_REQUIRED)) {
  const schema = schemas[name];
  if (!schema) {
    console.error("Missing schema for required fields:", name);
    process.exit(1);
  }
  for (const field of fields) {
    if (!schema.properties || !schema.properties[field]) {
      console.error(`Missing property ${name}.${field}`);
      process.exit(1);
    }
  }
  schema.required = [...new Set([...(schema.required || []), ...fields])];
}

// Length limits the description already states (an ISO 2-letter code), so the page doesn't repeat them.
const DOCS_NO_LENGTH = { PlaceDetailsDto: ["country"] };
for (const [name, fields] of Object.entries(DOCS_NO_LENGTH)) {
  for (const field of fields) {
    const prop = schemas[name].properties[field];
    if (!prop) {
      console.error(`Missing property for length limits: ${name}.${field}`);
      process.exit(1);
    }
    delete prop.minLength;
    delete prop.maxLength;
  }
}
// Descriptions for fields the API leaves undescribed.
// The API requires an email only for the main traveller (multiQuotes/utils/validations.utils.ts).
const DOCS_DESCRIPTIONS = {
  PaymentInfoDto: { paymentToken: "The single-use card token from your payment provider." },
  TravellerDto: { email: "Email address. Required for the main traveller." },
};
for (const [name, fields] of Object.entries(DOCS_DESCRIPTIONS)) {
  for (const [field, description] of Object.entries(fields)) {
    const prop = schemas[name].properties[field];
    if (!prop) {
      console.error(`Missing property for description: ${name}.${field}`);
      process.exit(1);
    }
    prop.description = description;
  }
}
// paymentService's description lists its values, so the separate Options row would repeat them.
delete schemas.PaymentInfoDto.properties.paymentService.enum;
// Ahead of the API: the traveller carries its street address, which the API reads from Purchase policy's
// top-level address object. Shared by Get quote and Requote.
const TRAVELLER_ADDRESS_FIELDS = {
  streetAndNumber: "Street address and number.",
  city: "City.",
  zipCode: "ZIP code.",
};
for (const [key, description] of Object.entries(TRAVELLER_ADDRESS_FIELDS)) {
  const source = schemas.ResidencyDto.properties[key];
  if (!source) {
    console.error(`Missing address property: ResidencyDto.${key}`);
    process.exit(1);
  }
  if (schemas.TravellerDto.properties[key]) {
    console.error(`TravellerDto.${key} now comes from the API: remove it from TRAVELLER_ADDRESS_FIELDS`);
    process.exit(1);
  }
  schemas.TravellerDto.properties[key] = { ...source, description };
}
// Purchase policy's address: the policy holder's home address. The API's address is a $ref to ResidencyDto,
// which also carries Google Places fields (locality, label, googleId, fullCountryName) partners don't use.
// Inline, with only these fields: Mintlify renders a referenced object (allOf) with a narrower layout.
// areaLevel1 is required whenever address is sent (residency.dto.ts).
const PURCHASE_ADDRESS_FIELDS = {
  streetAndNumber: "Street address and number.",
  apartment: "Apartment or unit number.",
  city: "City.",
  zipCode: "ZIP code.",
  areaLevel1: "State, as a 2-letter US state code, such as `CA`, or the full state name.",
  country: "Country code. Only `US` is supported. Defaults to `US`.",
};
{
  const address = schemas.SaveAndPayDto.properties.address;
  if (!address) {
    console.error("Missing property: SaveAndPayDto.address");
    process.exit(1);
  }
  const properties = {};
  for (const [key, description] of Object.entries(PURCHASE_ADDRESS_FIELDS)) {
    const source = schemas.ResidencyDto.properties[key];
    if (!source) {
      console.error(`Missing address property: ResidencyDto.${key}`);
      process.exit(1);
    }
    const { nullable, enum: _enum, minLength, maxLength, ...rest } = source;
    properties[key] = { ...rest, description };
  }
  schemas.SaveAndPayDto.properties.address = {
    type: "object",
    description: "The policy holder's home address.",
    properties,
    required: ["areaLevel1"],
  };
}
const PROPERTY_ORDER = {
  TravellerDto: ["dateOfBirth", "state", "country", "email", "mainTraveller", "firstName", "lastName", "streetAndNumber", "city", "zipCode"],
  CreateMultiQuoteDto: ["departureDate", "returnDate", "destination", "tripCost", "tripType", "numberOfTravellers", "residence", "travellers", "context"],
  SaveAndPayDto: ["policyCodeHash", "paymentInfo", "address"],
  PaymentInfoDto: ["paymentService", "paymentToken"],
};
for (const [name, first] of Object.entries(PROPERTY_ORDER)) {
  const props = schemas[name].properties;
  const ordered = {};
  for (const key of first) if (props[key]) ordered[key] = props[key];
  for (const key of Object.keys(props)) if (!(key in ordered)) ordered[key] = props[key];
  schemas[name].properties = ordered;
}

// The bearer security scheme is the only Authorization field: Try it adds the "Bearer " prefix and
// the samples show "Bearer <token>". Any Authorization or Content-Type header the API's decorators
// declare is removed, so the page doesn't list Authorization twice. Content-Type is left out too:
// Mintlify ignores a header's example, default, and enum, so a declared Content-Type shows as an
// empty required field in Try it. Undeclared, Mintlify sends application/json from the request
// body's media type.
spec.components.securitySchemes.bearer.description = "Bearer token. See [Authentication](/flights/authentication).";
for (const key of Object.keys(RESPONSES)) {
  const [method, path] = key.split(" ");
  const op = spec.paths[path][method];
  const rest = (op.parameters || []).filter((p) => !(p.in === "header" && /^(authorization|content-type)$/i.test(p.name)));
  op.parameters = rest;
}

// NestJS returns 201 for every POST and 200 for GET and DELETE unless a route sets @HttpCode.
const SUCCESS = { post: "201", get: "200", delete: "200" };
for (const [key, errors] of Object.entries(RESPONSES)) {
  const [method, path] = key.split(" ");
  const op = spec.paths[path] && spec.paths[path][method];
  if (!op) {
    console.error("Missing operation for responses:", key);
    process.exit(1);
  }
  const success = Object.entries(op.responses || {}).find(([code]) => /^2/.test(code));
  if (!success) {
    console.error("No success response declared for", key);
    process.exit(1);
  }
  op.responses = { [SUCCESS[method]]: success[1], ...errors };
}

scan(spec, "spec");
for (const name of Object.keys(schemas)) if (/V2/.test(name)) visible.push(`schema ${name}`);
if (visible.length) {
  console.error("Version labels still visible:\n  " + visible.join("\n  "));
  process.exit(1);
}

fs.writeFileSync(out, yaml.dump(spec, { lineWidth: 100, noRefs: true }));
console.log("wrote", out, "with servers:", spec.servers.map((s) => s.url).join(", "));
